#include <LightGBM/tree.h>
#include <cstdio>
#include <cmath>
#include <limits>
#include <string>
#include <vector>
int main() {
  char buf[8193];
  auto* f=std::fopen("/work/heldout.txt","rb");
  if(!f) return 2;
  auto n=std::fread(buf,1,sizeof(buf),f);
  bool ok=std::feof(f) && !std::ferror(f); std::fclose(f);
  if(!ok || !n || n>8192) return 3;
  std::string data(buf,n);
  const double nan=std::numeric_limits<double>::quiet_NaN();
  const double rows[][2]={{0,0},{2,1},{3,0},{1,1},{nan,0},{3,nan},{nan,nan},{1.5,.5},{2,0}};
  double score[9]{};
  int picked[9][2]{};
  const std::string end="\nend of trees";
  std::size_t finish=data.find(end), pos=data.find("\nTree=0\n");
  if(finish==std::string::npos || pos==std::string::npos || pos>=finish) return 4;
  for(int i=0;i<2;++i) {
    const std::string tag="\nTree="+std::to_string(i)+"\n";
    if(data.compare(pos,tag.size(),tag)) return 5;
    const auto begin=pos+tag.size();
    auto next=data.find("\nTree=",begin);
    if(i==0 && (next==std::string::npos || next>=finish)) return 6;
    if(i==1 && next!=std::string::npos && next<finish) return 7;
    if(i==1) next=finish;
    std::string tree=data.substr(begin,next-begin)+"\n";
    std::size_t used=0;
    LightGBM::Tree upstream(tree.c_str(), &used);
    if(!used || used>tree.size()) return 8;
    for(int j=0;j<9;++j) {
      score[j]+=upstream.Predict(rows[j]);
      picked[j][i]=upstream.PredictLeafIndex(rows[j]);
    }
    pos=next;
  }
  for(int j=0;j<9;++j) {
    if(!std::isfinite(score[j])) return 9;
    std::printf("%d %d %.17g\n",picked[j][0],picked[j][1],score[j]);
  }
}

