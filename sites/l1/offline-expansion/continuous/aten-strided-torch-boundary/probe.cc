#include <cstdint>
#include <cstdio>
#include <cstring>
extern "C" void aten_mul_strided_f32(char**, const int64_t*, int64_t);
int main(){
 float a[]={1,9,-2,9,3,9}, b[]={4,-5,-6}, out[]={-1,99,-1,99,-1,99};
 char* p[]={reinterpret_cast<char*>(out),reinterpret_cast<char*>(a),reinterpret_cast<char*>(b)};
 const int64_t stride[]={8,8,4};
 aten_mul_strided_f32(p,stride,3);
 std::printf("[");
 for(int i=0;i<6;i++){uint32_t u; std::memcpy(&u,out+i,4);std::printf("%s%u",i?",":"",static_cast<unsigned>(u));}
 std::puts("]");
}
