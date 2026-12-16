// Genuine LightGBM C API, built into the archived CPython WASIp1 interpreter.
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <LightGBM/c_api.h>
#include "serial_model_gate.hpp"

#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <limits>
#include <memory>
#include <new>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#if !defined(__wasi__) || defined(_OPENMP) || defined(USE_SOCKET) || defined(USE_MPI)
#error "lx_lightgbm requires the fail-closed single-machine WASIp1 profile"
#endif

namespace {
constexpr char capsule_name[] = "lx_lightgbm.Booster.4.6.0";
constexpr int max_features = 32;
constexpr int max_train_rows = 1024;
constexpr int max_predict_rows = 128;
constexpr int max_rounds = 8;
constexpr int max_depth = 3;
constexpr int max_leaves = 1 << max_depth;
constexpr int64_t max_model_bytes = 65'536;
using lx_model_gate::Objective;
constexpr char settings_common[] =
    "tree_learner=serial device_type=cpu "
    "num_machines=1 num_threads=1 deterministic=true force_col_wise=true verbosity=-1 "
    "min_data_in_leaf=1 min_data_in_bin=1 max_bin=255 "
    "feature_pre_filter=false boost_from_average=false";

struct RefRelease {
  void operator()(PyObject* object) const { Py_XDECREF(object); }
};
using Ref = std::unique_ptr<PyObject, RefRelease>;

struct NativeModel {
  DatasetHandle dataset = nullptr;
  BoosterHandle booster = nullptr;
  int columns = 0;
  Objective objective = Objective::regression;
  ~NativeModel() {
    if (booster) LGBM_BoosterFree(booster);
    if (dataset) LGBM_DatasetFree(dataset);
  }
};

void Close(PyObject* capsule) {
  // A capsule's destruction may occur while Python already holds an exception.
  // Do not clear or replace that exception.
  auto* view = PyCapsule_GetPointer(capsule, capsule_name);
  delete static_cast<NativeModel*>(view);
}

PyObject* Hold(std::unique_ptr<NativeModel> model) {
  PyObject* result = PyCapsule_New(model.get(), capsule_name, Close);
  if (result) (void)model.release();
  return result;
}

NativeModel* Get(PyObject* capsule) {
  if (!PyCapsule_IsValid(capsule, capsule_name)) {
    PyErr_SetString(PyExc_TypeError, "expected a Booster from lx_lightgbm");
    return nullptr;
  }
  return static_cast<NativeModel*>(PyCapsule_GetPointer(capsule, capsule_name));
}

PyObject* LGBMError(const char* stage) {
  PyErr_Format(PyExc_RuntimeError, "%s: %s", stage, LGBM_GetLastError());
  return nullptr;
}

template <class F> PyObject* Protect(F fn) {
  try {
    return fn();
  } catch (const std::bad_alloc&) {
    return PyErr_NoMemory();
  } catch (const std::exception& error) {
    PyErr_SetString(PyExc_RuntimeError,error.what());
  } catch (...) {
    PyErr_SetString(PyExc_RuntimeError,"unknown native error");
  }
  return nullptr;
}

bool Sequence(PyObject* obj) {
  return PySequence_Check(obj) && !PyUnicode_Check(obj) && !PyBytes_Check(obj) &&
         !PyByteArray_Check(obj);
}

bool Size(PyObject* obj, int lo, int hi, const char* label, int* out) {
  if (!Sequence(obj)) {
    PyErr_Format(PyExc_TypeError,"%s must be a sized sequence",label);
    return false;
  }
  const Py_ssize_t count=PySequence_Size(obj);
  if (count < 0) return false;
  if (count < lo || count > hi) {
    PyErr_Format(PyExc_ValueError,"%s length must be in [%d,%d]",label,lo,hi);
    return false;
  }
  *out=static_cast<int>(count);
  return true;
}

bool Number(PyObject* obj,double* result,bool allow_missing=false) {
  if (allow_missing && obj==Py_None) {
    *result=std::numeric_limits<double>::quiet_NaN();
    return true;
  }
  if (!PyNumber_Check(obj) || PyBool_Check(obj) || PyComplex_Check(obj)) {
    PyErr_SetString(PyExc_TypeError,"expected a real, non-boolean number");
    return false;
  }
  const double x=PyFloat_AsDouble(obj);
  if (PyErr_Occurred()) return false;
  if (allow_missing && std::isnan(x)) {
    *result=std::numeric_limits<double>::quiet_NaN();
    return true;
  }
  if (!std::isfinite(x) || std::abs(x)>1e9) {
    PyErr_SetString(PyExc_ValueError,"values must be finite and within +/-1e9");
    return false;
  }
  *result=x;
  return true;
}

bool Matrix(PyObject* obj,int min_rows,int max_rows,int fixed_columns,
            std::vector<double>* values,int* rows,int* columns,bool allow_missing) {
  if (!Size(obj,min_rows,max_rows,"matrix",rows)) return false;
  *columns=fixed_columns;
  for (int i=0;i<*rows;++i) {
    Ref row(PySequence_GetItem(obj,i));
    if (!row) return false;
    int n=0;
    if (!Size(row.get(),*columns ? *columns : 1,
              *columns ? *columns : max_features,"row",&n)) return false;
    if (!*columns) {
      *columns=n;
      values->reserve(static_cast<size_t>(*rows)*n);
    }
    for (int j=0;j<n;++j) {
      Ref item(PySequence_GetItem(row.get(),j));
      double x=0;
      if (!item || !Number(item.get(),&x,allow_missing)) return false;
      values->push_back(x);
    }
  }
  return true;
}

PyObject* Train(PyObject*,PyObject* args,PyObject* kws) {
  return Protect([&]() -> PyObject* {
    static const char* const keys[]={"X","y","num_boost_round","max_depth","learning_rate","objective","group",nullptr};
    PyObject *xs=nullptr,*ys=nullptr,*groups=Py_None;
    int rounds=1,depth=1;
    double rate=1.0;
    const char* name="regression";
    if (!PyArg_ParseTupleAndKeywords(args,kws,"OO|$iidsO:train",keys,&xs,&ys,&rounds,&depth,&rate,&name,&groups))
      return nullptr;
    const bool binary=std::string_view(name)=="binary";
    const bool ranking=std::string_view(name)=="lambdarank";
    if (!binary && !ranking && std::string_view(name)!="regression") {
      PyErr_SetString(PyExc_ValueError,"objective must be regression, binary, or lambdarank");
      return nullptr;
    }
    if (ranking==(groups==Py_None)) {
      PyErr_SetString(PyExc_ValueError,"explicit group sizes are required only for lambdarank");
      return nullptr;
    }
    if (rounds<1 || rounds>max_rounds) {
      PyErr_SetString(PyExc_ValueError,"num_boost_round must be in [1,8]");
      return nullptr;
    }
    if (depth<1 || depth>max_depth || !(rate>=0.05 && rate<=1.0)) {
      PyErr_SetString(PyExc_ValueError,"max_depth must be in [1,3] and learning_rate in [0.05,1]");
      return nullptr;
    }
    char options[128];
    const int written=std::snprintf(options,sizeof(options),
        " max_depth=%d num_leaves=%d learning_rate=%.17g",depth,1<<depth,rate);
    if (written<0 || static_cast<size_t>(written)>=sizeof(options)) {
      PyErr_SetString(PyExc_RuntimeError,"cannot format bounded training options");
      return nullptr;
    }
    const char* profile=binary
        ? "boosting=gbdt objective=binary metric=binary_logloss sigmoid=1 use_missing=true zero_as_missing=false "
        : ranking
          ? "boosting=gbdt objective=lambdarank metric=ndcg eval_at=4 "
            "lambdarank_truncation_level=4 lambdarank_norm=false "
            "label_gain=0,1,3,7 sigmoid=1 use_missing=false zero_as_missing=false "
          : "boosting=gbdt objective=regression metric=l2 ";
    const std::string settings=std::string(profile)+settings_common+options;
    int n=0,d=0,ny=0;
    std::vector<double> x;
    if (!Matrix(xs,4,max_train_rows,0,&x,&n,&d,binary) || !Size(ys,n,n,"labels",&ny)) return nullptr;
    std::vector<int32_t> group_sizes;
    if (ranking) {
      int count=0,total=0;
      if (!Size(groups,2,64,"group",&count)) return nullptr;
      for (int i=0;i<count;++i) {
        Ref item(PySequence_GetItem(groups,i));
        if (!item) return nullptr;
        if (!PyLong_CheckExact(item.get())) {
          PyErr_SetString(PyExc_TypeError,"group sizes must be plain integers");
          return nullptr;
        }
        const long sz=PyLong_AsLong(item.get());
        if (PyErr_Occurred()) return nullptr;
        if (sz<2 || sz>64 || sz>n-total) {
          PyErr_SetString(PyExc_ValueError,"group sizes must be in [2,64] and sum to row count");
          return nullptr;
        }
        group_sizes.push_back(static_cast<int32_t>(sz));
        total+=static_cast<int>(sz);
      }
      if (total!=n) {
        PyErr_SetString(PyExc_ValueError,"group sizes must sum to row count");
        return nullptr;
      }
    }
    std::vector<float> y;
    y.reserve(ny);
    unsigned seen_classes=0;
    for (int i=0;i<ny;++i) {
      Ref item(PySequence_GetItem(ys,i));
      double label=0;
      if (!item || !Number(item.get(),&label)) return nullptr;
      if (ranking && (label<0.0 || label>3.0 || label!=std::floor(label))) {
        PyErr_SetString(PyExc_ValueError,"lambdarank labels must be ordinal integers in [0,3]");
        return nullptr;
      }
      if (binary) {
        if (label!=0.0 && label!=1.0) {
          PyErr_SetString(PyExc_ValueError,"binary labels must be exactly 0 or 1");
          return nullptr;
        }
        seen_classes|=1u<<static_cast<unsigned>(label);
      }
      if (std::abs(label)>std::numeric_limits<float>::max()) {
        PyErr_SetString(PyExc_ValueError,"label exceeds float32 range");
        return nullptr;
      }
      const float f=static_cast<float>(label);
      if (label!=0.0 && f==0.0f) {
        PyErr_SetString(PyExc_ValueError,"label underflows float32");
        return nullptr;
      }
      y.push_back(f);
    }
    if (binary && seen_classes!=3) {
      PyErr_SetString(PyExc_ValueError,"binary labels must contain both classes");
      return nullptr;
    }
    std::unique_ptr<NativeModel> m(new NativeModel);
    m->columns=d;
    m->objective=binary ? Objective::binary : ranking ? Objective::lambdarank : Objective::regression;
    if (LGBM_DatasetCreateFromMat(x.data(),C_API_DTYPE_FLOAT64,n,d,1,settings.c_str(),nullptr,&m->dataset)
        || !m->dataset) return LGBMError("DatasetCreateFromMat");
    if (LGBM_DatasetSetField(m->dataset,"label",y.data(),n,C_API_DTYPE_FLOAT32))
      return LGBMError("DatasetSetField");
    if (ranking) {
      const auto count=static_cast<int>(group_sizes.size());
      if (LGBM_DatasetSetField(m->dataset,"group",group_sizes.data(),count,C_API_DTYPE_INT32))
        return LGBMError("DatasetSetField(group)");
      int found=0,type=0,prefix=0;
      const void* values=nullptr;
      if (LGBM_DatasetGetField(m->dataset,"group",&found,&values,&type))
        return LGBMError("DatasetGetField(group)");
      if (!values || type!=C_API_DTYPE_INT32 || found!=count+1) {
        PyErr_SetString(PyExc_RuntimeError,"upstream query boundaries were not installed");
        return nullptr;
      }
      const auto* bounds=static_cast<const int32_t*>(values);
      for (int i=0;i<=count;++i) {
        if (bounds[i]!=prefix) {
          PyErr_SetString(PyExc_RuntimeError,"upstream query boundaries do not match input");
          return nullptr;
        }
        if (i<count) prefix+=group_sizes[i];
      }
    }
    if (LGBM_BoosterCreate(m->dataset,settings.c_str(),&m->booster) || !m->booster)
      return LGBMError("BoosterCreate");
    for (int i=0;i<rounds;++i) {
      int finished=0;
      if (LGBM_BoosterUpdateOneIter(m->booster,&finished)) return LGBMError("BoosterUpdateOneIter");
      if (finished) break;
    }
    int count=0;
    if (LGBM_BoosterNumberOfTotalModel(m->booster,&count)) return LGBMError("BoosterNumberOfTotalModel");
    if (count<1 || count>rounds) {
      PyErr_SetString(PyExc_RuntimeError,"invalid trained tree count");
      return nullptr;
    }
    return Hold(std::move(m));
  });
}

PyObject* Predict(PyObject*,PyObject* args,PyObject* kws) {
  return Protect([&]() -> PyObject* {
    static const char* const keys[]={"booster","X","pred_leaf",nullptr};
    PyObject* handle=nullptr;
    PyObject* input=nullptr;
    PyObject* leaf=Py_False;
    if (!PyArg_ParseTupleAndKeywords(args,kws,"OO|$O:predict",keys,&handle,&input,&leaf)) return nullptr;
    if (!PyBool_Check(leaf)) {
      PyErr_SetString(PyExc_TypeError,"pred_leaf must be a bool");
      return nullptr;
    }
    NativeModel* m=Get(handle);
    if (!m) return nullptr;
    std::vector<double> x;
    int n=0,d=0,trees=0;
    if (!Matrix(input,1,max_predict_rows,m->columns,&x,&n,&d,m->objective==Objective::binary))
      return nullptr;
    if (LGBM_BoosterNumberOfTotalModel(m->booster,&trees)) return LGBMError("BoosterNumberOfTotalModel");
    if (trees<1 || trees>max_rounds) {
      PyErr_SetString(PyExc_RuntimeError,"invalid prediction tree count");
      return nullptr;
    }
    const bool pred_leaf=leaf==Py_True;
    const int kind=pred_leaf ? C_API_PREDICT_LEAF_INDEX : C_API_PREDICT_NORMAL;
    const int width=pred_leaf ? trees : 1;
    const int64_t expected=static_cast<int64_t>(n)*width;
    int64_t needed=0;
    if (LGBM_BoosterCalcNumPredict(m->booster,n,kind,0,-1,&needed))
      return LGBMError("BoosterCalcNumPredict");
    if (needed!=expected) {
      PyErr_SetString(PyExc_RuntimeError,"unexpected prediction shape");
      return nullptr;
    }
    std::vector<double> output(static_cast<size_t>(needed));
    int64_t written=0;
    if (LGBM_BoosterPredictForMat(m->booster,x.data(),C_API_DTYPE_FLOAT64,n,d,1,kind,0,-1,
                                 "num_threads=1",&written,output.data())) return LGBMError("BoosterPredictForMat");
    if (written!=expected) {
      PyErr_SetString(PyExc_RuntimeError,"wrong prediction length");
      return nullptr;
    }
    Ref result(PyList_New(n));
    if (!result) return nullptr;
    for (int i=0;i<n;++i) {
      if (!pred_leaf) {
        if (!std::isfinite(output[i]) ||
            (m->objective==Objective::binary && (output[i]<0.0 || output[i]>1.0))) {
          PyErr_SetString(PyExc_RuntimeError,"invalid Booster score or probability");
          return nullptr;
        }
        PyObject* value=PyFloat_FromDouble(output[i]);
        if (!value) return nullptr;
        PyList_SET_ITEM(result.get(),i,value);
      } else {
        Ref row(PyList_New(width));
        if (!row) return nullptr;
        for (int j=0;j<width;++j) {
          const double v=output[i*width+j];
          if (!(v>=0.0 && v<max_leaves && std::floor(v)==v)) {
            PyErr_SetString(PyExc_RuntimeError,"invalid bounded-tree leaf ID");
            return nullptr;
          }
          PyObject* value=PyLong_FromLong(static_cast<long>(v));
          if (!value) return nullptr;
          PyList_SET_ITEM(row.get(),j,value);
        }
        PyList_SET_ITEM(result.get(),i,row.release());
      }
    }
    return result.release();
  });
}

bool Serialize(const NativeModel* m,std::vector<char>* text) {
  int64_t n=0;
  if (LGBM_BoosterSaveModelToString(m->booster,0,-1,C_API_FEATURE_IMPORTANCE_GAIN,0,&n,nullptr)) {
    LGBMError("BoosterSaveModelToString length");
    return false;
  }
  if (n<2 || n>max_model_bytes) {
    PyErr_SetString(PyExc_ValueError,"Booster model exceeds bounded serialization size");
    return false;
  }
  text->resize(static_cast<size_t>(n));
  int64_t written=0;
  if (LGBM_BoosterSaveModelToString(m->booster,0,-1,C_API_FEATURE_IMPORTANCE_GAIN,n,&written,text->data())) {
    LGBMError("BoosterSaveModelToString");
    return false;
  }
  if (written!=n || text->back()!='\0') {
    PyErr_SetString(PyExc_RuntimeError,"unexpected model output");
    return false;
  }
  return true;
}

bool SerializedEnvelope(const NativeModel* m,std::vector<char>* text,lx_model_gate::Envelope* envelope) {
  if (!Serialize(m,text)) return false;
  if (!lx_model_gate::admit(std::string_view(text->data(),text->size()-1),envelope,true) ||
      envelope->features!=m->columns || envelope->objective!=m->objective) {
    PyErr_SetString(PyExc_RuntimeError,"upstream model outside LX's numeric serial envelope");
    return false;
  }
  return true;
}

PyObject* ModelText(PyObject*,PyObject* arg) {
  return Protect([&]() -> PyObject* {
    NativeModel* m=Get(arg);
    std::vector<char> text;
    lx_model_gate::Envelope envelope;
    if (!m || !SerializedEnvelope(m,&text,&envelope)) return nullptr;
    return PyUnicode_DecodeASCII(text.data(),static_cast<Py_ssize_t>(envelope.bytes),"strict");
  });
}

PyObject* Restore(std::string_view text,const lx_model_gate::Envelope& envelope) {
  const std::string canonical(text.substr(0,envelope.bytes));
  std::unique_ptr<NativeModel> copy(new NativeModel);
  copy->columns=envelope.features;
  copy->objective=envelope.objective;
  int rounds=0,features=0;
  if (LGBM_BoosterLoadModelFromString(canonical.c_str(),&rounds,&copy->booster) || !copy->booster)
    return LGBMError("BoosterLoadModelFromString");
  if (LGBM_BoosterGetNumFeature(copy->booster,&features)) return LGBMError("BoosterGetNumFeature");
  if (rounds!=envelope.trees || features!=envelope.features) {
    PyErr_SetString(PyExc_RuntimeError,"wrong reloaded model shape");
    return nullptr;
  }
  return Hold(std::move(copy));
}

PyObject* Reload(PyObject*,PyObject* arg) {
  return Protect([&]() -> PyObject* {
    NativeModel* m=Get(arg);
    std::vector<char> text;
    lx_model_gate::Envelope envelope;
    if (!m || !SerializedEnvelope(m,&text,&envelope)) return nullptr;
    return Restore(std::string_view(text.data(),text.size()-1),envelope);
  });
}

PyObject* LoadModel(PyObject*,PyObject* arg) {
  return Protect([&]() -> PyObject* {
    if (!PyUnicode_Check(arg)) {
      PyErr_SetString(PyExc_TypeError,"model_from_string takes LX serial model text");
      return nullptr;
    }
    // UTF-8 expansion is also bounded before encoding.
    if (PyUnicode_GetLength(arg)>static_cast<Py_ssize_t>(lx_model_gate::bytes_max)) {
      PyErr_SetString(PyExc_ValueError,"model exceeds bounded input size");
      return nullptr;
    }
    Py_ssize_t n=0;
    const char* s=PyUnicode_AsUTF8AndSize(arg,&n);
    if (!s) return nullptr;
    const std::string_view text(s,static_cast<size_t>(n));
    lx_model_gate::Envelope envelope;
    if (!lx_model_gate::admit(text,&envelope)) {
      PyErr_SetString(PyExc_ValueError,"not a bounded LX serial numeric LightGBM 4.6.0 model");
      return nullptr;
    }
    return Restore(text,envelope);
  });
}

PyObject* Importance(PyObject*,PyObject* args,PyObject* kws) {
  return Protect([&]() -> PyObject* {
    static const char* const keys[]={"booster","gain",nullptr};
    PyObject* arg=nullptr;
    PyObject* gain=Py_True;
    if (!PyArg_ParseTupleAndKeywords(args,kws,"O|$O:feature_importance",keys,&arg,&gain)) return nullptr;
    if (!PyBool_Check(gain)) {
      PyErr_SetString(PyExc_TypeError,"gain must be a bool");
      return nullptr;
    }
    const NativeModel* m=Get(arg);
    if (!m) return nullptr;
    std::vector<double> scores(m->columns);
    const int kind=gain==Py_True ? C_API_FEATURE_IMPORTANCE_GAIN : C_API_FEATURE_IMPORTANCE_SPLIT;
    if (LGBM_BoosterFeatureImportance(m->booster,-1,kind,scores.data())) return LGBMError("BoosterFeatureImportance");
    Ref output(PyList_New(m->columns));
    if (!output) return nullptr;
    for (int i=0;i<m->columns;++i) {
      if (!std::isfinite(scores[i]) || scores[i]<0) {
        PyErr_SetString(PyExc_RuntimeError,"invalid feature importance");
        return nullptr;
      }
      PyObject* x=PyFloat_FromDouble(scores[i]);
      if (!x) return nullptr;
      PyList_SET_ITEM(output.get(),i,x);
    }
    return output.release();
  });
}

PyObject* Trees(PyObject*,PyObject* arg) {
  NativeModel* m=Get(arg);
  int n=0;
  if (!m) return nullptr;
  if (LGBM_BoosterNumberOfTotalModel(m->booster,&n)) return LGBMError("BoosterNumberOfTotalModel");
  return PyLong_FromLong(n);
}

PyMethodDef methods[]={
  {"train",reinterpret_cast<PyCFunction>(Train),METH_VARARGS|METH_KEYWORDS,
   "Train bounded original LightGBM 4.6.0 CPU serial regression, binary or grouped LambdaRank trees."},
  {"predict",reinterpret_cast<PyCFunction>(Predict),METH_VARARGS|METH_KEYWORDS,
   "Return upstream regression scores/binary probabilities, or row-by-tree leaf IDs."},
  {"model_to_string",ModelText,METH_O,"Serialize a live native Booster using upstream model text."},
  {"reload",Reload,METH_O,"Serialize and reload a live native Booster."},
  {"model_from_string",LoadModel,METH_O,"Load bounded LX serial LightGBM numeric-tree text, after structural admission."},
  {"feature_importance",reinterpret_cast<PyCFunction>(Importance),METH_VARARGS|METH_KEYWORDS,
   "Return upstream feature importances by gain (default) or split count."},
  {"num_trees",Trees,METH_O,"Return the upstream model count."},
  {nullptr,nullptr,0,nullptr}
};
PyModuleDef_Slot slots[]={
  {Py_mod_multiple_interpreters,Py_MOD_MULTIPLE_INTERPRETERS_NOT_SUPPORTED},
  {0,nullptr}
};
PyModuleDef module={
  PyModuleDef_HEAD_INIT,"lx_lightgbm",
  "Bounded original LightGBM 4.6.0 serial Booster for LX. Not the upstream Python package.",
  0,methods,slots,nullptr,nullptr,nullptr
};
} // namespace

PyMODINIT_FUNC PyInit_lx_lightgbm() { return PyModuleDef_Init(&module); }
