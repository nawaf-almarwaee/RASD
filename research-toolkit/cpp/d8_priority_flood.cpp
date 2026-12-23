// Experimental D8 priority-flood routing on a square metric DEM; inclusive cell accumulation.
// NaN cells are treated as open boundary; outer DEM edge outlets; no invented drains.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <queue>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
template<class T> void write_raw(const string& p,const vector<T>& v){ofstream f(p,ios::binary);f.write(reinterpret_cast<const char*>(v.data()),v.size()*sizeof(T));if(!f)throw runtime_error("write failed");}
int main(int argc,char**argv){
try{
 if(argc!=5)throw runtime_error("usage: d8 width height dem_float32.raw out_prefix");
 int w=stoi(argv[1]),h=stoi(argv[2]);uint64_t nn=uint64_t(w)*h;
 if(w<3||h<3||nn>uint64_t(INT32_MAX))throw runtime_error("unsupported grid");
 int n=int(nn);string prefix=argv[4];vector<float> z(n);
 ifstream f(argv[3],ios::binary);f.read(reinterpret_cast<char*>(z.data()),n*sizeof(float));if(!f||f.peek()!=EOF)throw runtime_error("input size");
 constexpr int UNSEEN=-2,OUTLET=-1;vector<int32_t> par(n,UNSEEN),order;order.reserve(n);
 const int dr[8]={0,1,1,1,0,-1,-1,-1},dc[8]={1,1,0,-1,-1,-1,0,1},code[8]={1,2,4,8,16,32,64,128};
 struct Node{float z;int i;};struct Cmp{bool operator()(const Node&a,const Node&b)const{return a.z>b.z||(a.z==b.z&&a.i>b.i);}};
 priority_queue<Node,vector<Node>,Cmp> q;uint64_t valid=0;
 auto neighbor=[&](int i,int k){int r=i/w+dr[k],c=i%w+dc[k];return r>=0&&r<h&&c>=0&&c<w?r*w+c:-1;};
 for(int i=0;i<n;i++){
  if(!isfinite(z[i]))continue;valid++;bool edge=false;
  for(int k=0;k<8;k++){int j=neighbor(i,k);if(j<0||!isfinite(z[j])){edge=true;break;}}
  if(edge){par[i]=OUTLET;q.push({z[i],i});}
 }
 if(!valid||q.empty())throw runtime_error("no valid cells/outlets");
 uint64_t filled=0;double max_fill=0;
 while(!q.empty()){
  auto p=q.top();q.pop();order.push_back(p.i);
  for(int k=0;k<8;k++){int j=neighbor(p.i,k);if(j<0||par[j]!=UNSEEN||!isfinite(z[j]))continue;
   par[j]=p.i;float orig=z[j];if(orig<p.z){z[j]=p.z;filled++;max_fill=max(max_fill,double(p.z)-orig);}
   q.push({z[j],j});
  }
 }
 if(order.size()!=valid)throw runtime_error("disconnected cells");
 vector<uint8_t> dir(n,255);vector<uint32_t> acc(n,0);
 for(int i:order){acc[i]=1;if(par[i]==OUTLET){dir[i]=0;continue;}int best=-1;double drop=0;
  for(int k=0;k<8;k++){int j=neighbor(i,k);if(j<0||!isfinite(z[j]))continue;double d=(double(z[i])-z[j])/((k%2)?sqrt(2.):1.);
   if(d>drop){drop=d;best=k;}}
  if(best<0){for(int k=0;k<8;k++)if(neighbor(i,k)==par[i]){best=k;break;}}
  if(best<0)throw runtime_error("no downstream direction");
  par[i]=neighbor(i,best);dir[i]=code[best];
 }
 uint64_t outlet_total=0,outlets=0;uint32_t max_acc=0;
 for(auto it=order.rbegin();it!=order.rend();++it){int i=*it;max_acc=max(max_acc,acc[i]);if(par[i]==OUTLET){outlet_total+=acc[i];outlets++;}else acc[par[i]]+=acc[i];}
 if(outlet_total!=valid)throw runtime_error("flow conservation failed");
 write_raw(prefix+"_dir.raw",dir);write_raw(prefix+"_acc.raw",acc);
 cout<<"{\"valid_cells\":"<<valid<<",\"filled_cells\":"<<filled<<",\"max_fill_m\":"<<max_fill<<",\"outlets\":"<<outlets<<",\"outlet_accumulation_total\":"<<outlet_total<<",\"max_accumulation_cells\":"<<max_acc<<"}\n";
 return 0;
}catch(const exception&e){cerr<<e.what()<<"\n";return 1;}
}
