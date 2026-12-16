// Deliberately tiny host-only grammar test, not a guest or a learner.
#include <fstream>
#include <iostream>
#include <iterator>
#include "serial_model_gate.hpp"
std::string change(std::string s,std::string a,std::string b) {
  s.replace(s.find(a),a.size(),b);
  return s;
}
int main(int argc,char** argv) {
  std::ifstream f(argv[1],std::ios::binary);
  const std::string real((std::istreambuf_iterator<char>(f)),{});
  lx_model_gate::Envelope e;
  if (!lx_model_gate::admit(real,&e)) { std::cerr<<"legacy model rejected\n"; return 1; }
  const std::string binary=change(real,"objective=regression","objective=binary sigmoid:1");
  if (!lx_model_gate::admit(binary,&e)) { std::cerr<<"binary numeric grammar not supported\n"; return 2; }
  for (const auto& bad : {change(binary,"sigmoid:1","sigmoid:2"),
                         change(binary,"num_class=1","num_class=2"),
                         change(binary,"objective=binary sigmoid:1","objective=binary sigmoid:nan"),
                         binary+"parser:\nrefused\n"}) {
    if (lx_model_gate::admit(bad,&e)) { std::cerr<<"unsupported envelope accepted\n"; return 3; }
  }
  std::cout<<"legacy and binary accept; 4 negatives reject\n";
}
