// Exact separable squared Euclidean distance transform, rank threshold.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <limits>
#include <vector>
using namespace std;
int main(int argc,char**argv){
 if(argc!=7)return 2;
 int w=atoi(argv[1]),h=atoi(argv[2]),rank=atoi(argv[3]);double res=atof(argv[4]);size_t n=size_t(w)*h;
 if(w<=0||h<=0||rank<1||rank>8||res<=0||w>30000||h>30000)return 2;
 vector<uint8_t> a(n);ifstream in(argv[5],ios::binary);in.read((char*)a.data(),n);if(!in||in.peek()!=EOF)return 3;
 const int32_t INF=INT32_MAX;
 vector<int32_t> f(n,INF);
 #pragma omp parallel for schedule(static)
 for(int y=0;y<h;y++){
  size_t row=size_t(y)*w;int last=-1;
  for(int x=0;x<w;x++){auto q=a[row+x];if(q>=rank&&q<=8)last=x;if(last>=0){int dx=x-last;f[row+x]=dx*dx;}}
  last=-1;
  for(int x=w-1;x>=0;x--){auto q=a[row+x];if(q>=rank&&q<=8)last=x;if(last>=0){int dx=last-x;f[row+x]=min(f[row+x],dx*dx);}}
 }
 a.clear();a.shrink_to_fit();
 vector<float> result(n,-9999);
 int fail=0;
 #pragma omp parallel for schedule(dynamic) reduction(+:fail)
 for(int bx=0;bx<w;bx+=32){
  int width=min(32,w-bx);vector<int> g(size_t(width)*h);
  for(int y=0;y<h;y++)for(int c=0;c<width;c++)g[size_t(c)*h+y]=f[size_t(y)*w+bx+c];
  vector<float> dst(size_t(width)*h);vector<int> v(h);vector<double> z(h+1);
  for(int c=0;c<width;c++){
   auto base=size_t(c)*h;int k=-1;
   for(int q=0;q<h;q++){
    if(g[base+q]==INF)continue;
    double s=-numeric_limits<double>::infinity();
    while(k>=0){int p=v[k];s=(double(g[base+q])+double(q)*q-double(g[base+p])-double(p)*p)/(2.*(q-p));if(s>z[k])break;k--;}
    if(k<0)s=-numeric_limits<double>::infinity();
    ++k;v[k]=q;z[k]=s;z[k+1]=numeric_limits<double>::infinity();
   }
   if(k<0){fail++;continue;}
   k=0;for(int q=0;q<h;q++){while(z[k+1]<q)k++;int d=q-v[k];dst[base+q]=float(res*sqrt(double(g[base+v[k]])+double(d)*d));}
  }
  for(int y=0;y<h;y++)for(int c=0;c<width;c++)result[size_t(y)*w+bx+c]=dst[size_t(c)*h+y];
 }
 if(fail)return 4;
 ofstream out(argv[6],ios::binary);out.write((char*)result.data(),n*sizeof(float));return out?0:5;
}
