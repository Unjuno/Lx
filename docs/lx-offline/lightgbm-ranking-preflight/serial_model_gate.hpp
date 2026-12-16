// Narrow admission for model text emitted by this serial numeric Booster only.
// This validates ABI data, never implements prediction or training.
#pragma once
#include <array>
#include <cerrno>
#include <cmath>
#include <cstdlib>
#include <string>
#include <string_view>
#include <vector>

namespace lx_model_gate {
constexpr int features_max=32, trees_max=8, leaves_max=8, depth_max=3;
constexpr size_t bytes_max=65536;
using View=std::string_view;
enum class Objective { regression, binary, lambdarank };

inline bool line(View* in,View* out) {
  const size_t end=in->find('\n');
  if (end==View::npos) return false;
  *out=in->substr(0,end);
  in->remove_prefix(end+1);
  return true;
}
inline bool literal(View* in,View expected) {
  View v;
  return line(in,&v) && v==expected;
}
inline bool field(View* in,View key,View* value) {
  View next;
  if (!line(in,&next) || next.substr(0,key.size())!=key || next.size()<=key.size() ||
      next[key.size()]!='=') return false;
  *value=next.substr(key.size()+1);
  return true;
}
inline bool integer(View v,int low,int high,int* out) {
  if (v.empty() || v.size()>10) return false;
  const bool negative=v[0]=='-';
  if (negative) v.remove_prefix(1);
  if (v.empty() || v.size()>9) return false;
  int n=0;
  for (const char c:v) {
    if (c<'0' || c>'9') return false;
    n=10*n+(c-'0');
  }
  if (negative) n=-n;
  if (n<low || n>high) return false;
  *out=n;
  return true;
}
inline bool real(View v,double low,double high) {
  if (v.empty() || v.size()>48) return false;
  for (const char c:v)
    if (!(c>='0' && c<='9') && c!='-' && c!='+' && c!='.' && c!='e' && c!='E')
      return false;
  char* end=nullptr;
  const std::string token(v);
  errno=0;
  const double result=std::strtod(token.c_str(),&end);
  return !errno && end!=token.c_str() && !*end &&
         std::isfinite(result) && result>=low && result<=high;
}
template<class Fn>
inline bool tokens(View v,int count,Fn fn) {
  int j=0;
  while (!v.empty()) {
    const size_t end=v.find(' ');
    if (++j>count || !fn(v.substr(0,end),j-1)) return false;
    if (end==View::npos) break;
    v.remove_prefix(end+1);
    if (v.empty()) return false;
  }
  return j==count;
}
inline bool IntField(View* in,View key,int lo,int hi,int* v) {
  View values;
  return field(in,key,&values) && integer(values,lo,hi,v);
}
inline bool Ints(View* in,View key,int n,int lo,int hi,int* into=nullptr) {
  View v;
  return field(in,key,&v) && tokens(v,n,[&](View item,int i) {
    int x;
    if (!integer(item,lo,hi,&x)) return false;
    if (into) into[i]=x;
    return true;
  });
}
inline bool Reals(View* in,View key,int n,double lo,double hi,bool empty=false) {
  View v;
  return field(in,key,&v) && ((empty && v.empty()) ||
         tokens(v,n,[&](View item,int) { return real(item,lo,hi); }));
}

struct Shape {
  int leaves;
  std::array<int,leaves_max-1> left{}, right{};
  std::array<bool,leaves_max-1> nodes{};
  std::array<bool,leaves_max> terminals{};

  bool walk(int node,int depth) {
    if (node<0) {
      const int leaf=-node-1;
      if (leaf>=leaves || terminals[leaf] || depth>depth_max) return false;
      terminals[leaf]=true;
      return true;
    }
    if (node>=leaves-1 || nodes[node] || depth>=depth_max) return false;
    nodes[node]=true;
    return walk(left[node],depth+1) && walk(right[node],depth+1);
  }
  bool valid() {
    if (leaves==1) return true;
    if (!walk(0,0)) return false;
    for (int i=0;i<leaves-1;++i) if (!nodes[i]) return false;
    for (int i=0;i<leaves;++i) if (!terminals[i]) return false;
    return true;
  }
};

inline bool Thresholds(View values,int n,Objective objective,
                       const std::array<int,leaves_max-1>& decisions) {
  return tokens(values,n,[&](View v,int i) {
    if (real(v,-1e30,1e30)) return true;
    // Tree::ToString retains the final finite-bin's +inf upper bound when
    // a numerical split sends all bounded finite values left, and NaN right.
    // 8 = numeric, MissingType::NaN, default right; retain only this spelling.
    return objective==Objective::binary && decisions[i]==8 && v=="inf";
  });
}
inline bool tree(View block,int dimensions,int index,Objective objective) {
  int leaves=0,dummy=0;
  constexpr double large=1e30;
  if (!literal(&block,"Tree="+std::to_string(index)) ||
      !IntField(&block,"num_leaves",1,leaves_max,&leaves) ||
      !IntField(&block,"num_cat",0,0,&dummy)) return false;
  const int n=leaves-1;
  Shape shape{leaves};
  std::array<int,leaves_max-1> decisions{};
  View thresholds;
  if (!Ints(&block,"split_feature",n,0,dimensions-1) ||
      !Reals(&block,"split_gain",n,0,large) ||
      !field(&block,"threshold",&thresholds) ||
      !Ints(&block,"decision_type",n,0,10,decisions.data()) ||
      !Thresholds(thresholds,n,objective,decisions) ||
      !Ints(&block,"left_child",n,-leaves,n-1,shape.left.data()) ||
      !Ints(&block,"right_child",n,-leaves,n-1,shape.right.data()) ||
      !Reals(&block,"leaf_value",leaves,-large,large) ||
      !Reals(&block,"leaf_weight",leaves,0,large,leaves==1) ||
      !Ints(&block,"leaf_count",leaves,0,1024) ||
      !Reals(&block,"internal_value",n,-large,large) ||
      !Reals(&block,"internal_weight",n,0,large) ||
      !Ints(&block,"internal_count",n,0,1024) ||
      !IntField(&block,"is_linear",0,0,&dummy) ||
      !Reals(&block,"shrinkage",1,0.0,1.0) ||
      !literal(&block,"") || !literal(&block,"") || !block.empty() ||
      !shape.valid()) return false;
  for (int i=0;i<n;++i) {
    if (decisions[i]&1) return false;
    if (objective==Objective::lambdarank && decisions[i]!=0 && decisions[i]!=2) return false;
    // Binary training explicitly distinguishes a real zero from missing.
    if (objective==Objective::binary && (decisions[i]>>2)==1) return false;
  }
  return true;
}

struct Envelope {
  int features=0,trees=0;
  size_t bytes=0;
  Objective objective=Objective::regression;
};
inline bool admit(View text,Envelope* output,bool own_trailing_metadata=false) {
  if (text.empty() || text.size()>bytes_max) return false;
  for (const char c:text) if (c!='\n' && (c<32 || c>126)) return false;
  View in=text,v;
  int max_index=0;
  if (!literal(&in,"tree") || !literal(&in,"version=v4") ||
      !literal(&in,"num_class=1") || !literal(&in,"num_tree_per_iteration=1") ||
      !literal(&in,"label_index=0") ||
      !IntField(&in,"max_feature_idx",0,features_max-1,&max_index) ||
      !field(&in,"objective",&v)) return false;
  Objective objective;
  if (v=="regression") objective=Objective::regression;
  else if (v=="binary sigmoid:1") objective=Objective::binary;
  else if (v=="lambdarank") objective=Objective::lambdarank;
  else return false;
  const int cols=max_index+1;
  if (!field(&in,"feature_names",&v) ||
      !tokens(v,cols,[](View n,int i) { return n=="Column_"+std::to_string(i); }) ||
      !field(&in,"feature_infos",&v) ||
      !tokens(v,cols,[](View s,int) {
        if (s=="none") return true;
        if (s.size()<5 || s.front()!='[' || s.back()!=']') return false;
        s=s.substr(1,s.size()-2);
        const auto c=s.find(':');
        return c!=View::npos && real(s.substr(0,c),-1e9,1e9) && real(s.substr(c+1),-1e9,1e9);
      }) ||
      !field(&in,"tree_sizes",&v) || v.empty()) return false;
  int n=1;
  for (char c:v) n+=c==' ';
  std::array<int,trees_max> sizes{};
  if (n>trees_max || !tokens(v,n,[&](View s,int i) {
        return integer(s,1,static_cast<int>(bytes_max),&sizes[i]);
      }) || !literal(&in,"")) return false;
  for (int i=0;i<n;++i) {
    const auto count=static_cast<size_t>(sizes[i]);
    if (count>in.size() || !tree(in.substr(0,count),cols,i,objective)) return false;
    in.remove_prefix(count);
  }
  if (!literal(&in,"end of trees") || (!own_trailing_metadata && !in.empty())) return false;
  output->objective=objective;
  output->features=cols;
  output->trees=n;
  output->bytes=text.size()-in.size();
  return true;
}
}  // namespace lx_model_gate
