// Independently authored source-only typed closure. Requires official LightGBM 4.6.0 header.
#pragma once
#include <LightGBM/c_api.h>
#include <type_traits>
namespace lx_lightgbm_dense {
struct NativeApi {
  using LGBM_GetLastError_type = const char* (*)();
  LGBM_GetLastError_type LGBM_GetLastError;
  using LGBM_RegisterLogCallback_type = int (*)(void (*)(const char*));
  LGBM_RegisterLogCallback_type LGBM_RegisterLogCallback;
  using LGBM_DumpParamAliases_type = int (*)(int64_t,int64_t*,char*);
  LGBM_DumpParamAliases_type LGBM_DumpParamAliases;
  using LGBM_DatasetCreateFromMat_type = int (*)(const void*,int,int32_t,int32_t,int,const char*,DatasetHandle,DatasetHandle*);
  LGBM_DatasetCreateFromMat_type LGBM_DatasetCreateFromMat;
  using LGBM_DatasetSetField_type = int (*)(DatasetHandle,const char*,const void*,int,int);
  LGBM_DatasetSetField_type LGBM_DatasetSetField;
  using LGBM_DatasetGetField_type = int (*)(DatasetHandle,const char*,int*,const void**,int*);
  LGBM_DatasetGetField_type LGBM_DatasetGetField;
  using LGBM_DatasetGetNumFeature_type = int (*)(DatasetHandle,int*);
  LGBM_DatasetGetNumFeature_type LGBM_DatasetGetNumFeature;
  using LGBM_DatasetGetFeatureNames_type = int (*)(DatasetHandle,int,int*,size_t,size_t*,char**);
  LGBM_DatasetGetFeatureNames_type LGBM_DatasetGetFeatureNames;
  using LGBM_DatasetFree_type = int (*)(DatasetHandle);
  LGBM_DatasetFree_type LGBM_DatasetFree;
  using LGBM_BoosterCreate_type = int (*)(DatasetHandle,const char*,BoosterHandle*);
  LGBM_BoosterCreate_type LGBM_BoosterCreate;
  using LGBM_BoosterGetNumClasses_type = int (*)(BoosterHandle,int*);
  LGBM_BoosterGetNumClasses_type LGBM_BoosterGetNumClasses;
  using LGBM_BoosterGetEvalCounts_type = int (*)(BoosterHandle,int*);
  LGBM_BoosterGetEvalCounts_type LGBM_BoosterGetEvalCounts;
  using LGBM_BoosterGetEvalNames_type = int (*)(BoosterHandle,int,int*,size_t,size_t*,char**);
  LGBM_BoosterGetEvalNames_type LGBM_BoosterGetEvalNames;
  using LGBM_BoosterUpdateOneIter_type = int (*)(BoosterHandle,int*);
  LGBM_BoosterUpdateOneIter_type LGBM_BoosterUpdateOneIter;
  using LGBM_BoosterSaveModelToString_type = int (*)(BoosterHandle,int,int,int,int64_t,int64_t*,char*);
  LGBM_BoosterSaveModelToString_type LGBM_BoosterSaveModelToString;
  using LGBM_BoosterFree_type = int (*)(BoosterHandle);
  LGBM_BoosterFree_type LGBM_BoosterFree;
  using LGBM_BoosterLoadModelFromString_type = int (*)(const char*,int*,BoosterHandle*);
  LGBM_BoosterLoadModelFromString_type LGBM_BoosterLoadModelFromString;
  using LGBM_BoosterGetCurrentIteration_type = int (*)(BoosterHandle,int*);
  LGBM_BoosterGetCurrentIteration_type LGBM_BoosterGetCurrentIteration;
  using LGBM_BoosterCalcNumPredict_type = int (*)(BoosterHandle,int,int,int,int,int64_t*);
  LGBM_BoosterCalcNumPredict_type LGBM_BoosterCalcNumPredict;
  using LGBM_BoosterPredictForMat_type = int (*)(BoosterHandle,const void*,int,int32_t,int32_t,int,int,int,int,const char*,int64_t*,double*);
  LGBM_BoosterPredictForMat_type LGBM_BoosterPredictForMat;
};
static_assert(std::is_same<decltype(&::LGBM_GetLastError), NativeApi::LGBM_GetLastError_type>::value, "LightGBM ABI: LGBM_GetLastError");
static_assert(std::is_same<decltype(&::LGBM_RegisterLogCallback), NativeApi::LGBM_RegisterLogCallback_type>::value, "LightGBM ABI: LGBM_RegisterLogCallback");
static_assert(std::is_same<decltype(&::LGBM_DumpParamAliases), NativeApi::LGBM_DumpParamAliases_type>::value, "LightGBM ABI: LGBM_DumpParamAliases");
static_assert(std::is_same<decltype(&::LGBM_DatasetCreateFromMat), NativeApi::LGBM_DatasetCreateFromMat_type>::value, "LightGBM ABI: LGBM_DatasetCreateFromMat");
static_assert(std::is_same<decltype(&::LGBM_DatasetSetField), NativeApi::LGBM_DatasetSetField_type>::value, "LightGBM ABI: LGBM_DatasetSetField");
static_assert(std::is_same<decltype(&::LGBM_DatasetGetField), NativeApi::LGBM_DatasetGetField_type>::value, "LightGBM ABI: LGBM_DatasetGetField");
static_assert(std::is_same<decltype(&::LGBM_DatasetGetNumFeature), NativeApi::LGBM_DatasetGetNumFeature_type>::value, "LightGBM ABI: LGBM_DatasetGetNumFeature");
static_assert(std::is_same<decltype(&::LGBM_DatasetGetFeatureNames), NativeApi::LGBM_DatasetGetFeatureNames_type>::value, "LightGBM ABI: LGBM_DatasetGetFeatureNames");
static_assert(std::is_same<decltype(&::LGBM_DatasetFree), NativeApi::LGBM_DatasetFree_type>::value, "LightGBM ABI: LGBM_DatasetFree");
static_assert(std::is_same<decltype(&::LGBM_BoosterCreate), NativeApi::LGBM_BoosterCreate_type>::value, "LightGBM ABI: LGBM_BoosterCreate");
static_assert(std::is_same<decltype(&::LGBM_BoosterGetNumClasses), NativeApi::LGBM_BoosterGetNumClasses_type>::value, "LightGBM ABI: LGBM_BoosterGetNumClasses");
static_assert(std::is_same<decltype(&::LGBM_BoosterGetEvalCounts), NativeApi::LGBM_BoosterGetEvalCounts_type>::value, "LightGBM ABI: LGBM_BoosterGetEvalCounts");
static_assert(std::is_same<decltype(&::LGBM_BoosterGetEvalNames), NativeApi::LGBM_BoosterGetEvalNames_type>::value, "LightGBM ABI: LGBM_BoosterGetEvalNames");
static_assert(std::is_same<decltype(&::LGBM_BoosterUpdateOneIter), NativeApi::LGBM_BoosterUpdateOneIter_type>::value, "LightGBM ABI: LGBM_BoosterUpdateOneIter");
static_assert(std::is_same<decltype(&::LGBM_BoosterSaveModelToString), NativeApi::LGBM_BoosterSaveModelToString_type>::value, "LightGBM ABI: LGBM_BoosterSaveModelToString");
static_assert(std::is_same<decltype(&::LGBM_BoosterFree), NativeApi::LGBM_BoosterFree_type>::value, "LightGBM ABI: LGBM_BoosterFree");
static_assert(std::is_same<decltype(&::LGBM_BoosterLoadModelFromString), NativeApi::LGBM_BoosterLoadModelFromString_type>::value, "LightGBM ABI: LGBM_BoosterLoadModelFromString");
static_assert(std::is_same<decltype(&::LGBM_BoosterGetCurrentIteration), NativeApi::LGBM_BoosterGetCurrentIteration_type>::value, "LightGBM ABI: LGBM_BoosterGetCurrentIteration");
static_assert(std::is_same<decltype(&::LGBM_BoosterCalcNumPredict), NativeApi::LGBM_BoosterCalcNumPredict_type>::value, "LightGBM ABI: LGBM_BoosterCalcNumPredict");
static_assert(std::is_same<decltype(&::LGBM_BoosterPredictForMat), NativeApi::LGBM_BoosterPredictForMat_type>::value, "LightGBM ABI: LGBM_BoosterPredictForMat");
const NativeApi& native_api();
} // namespace lx_lightgbm_dense
