// Experimental HAND through a previously validated D8 network.
// Routes to first downstream channel defined by accumulation threshold.
// Raw DEM below reference channel stays undefined (negative height flagged).
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <stdexcept>
#include <limits>
using namespace std;
template<class T>vector<T> readraw(const char* p,size_t n){ vector<T> v(n);ifstream f(p,ios::binary);f.read((char*)v.data(),n*sizeof(T));if(!f||f.peek()!=EOF)throw runtime_error("bad raw size");return v; }
int main(int argc,char**argv){try{
 if(argc!=8)throw runtime_error("usage: hand w h min_acc dem.raw dir.raw acc.raw hand.raw");
 int w=stoi(argv[1]),h=stoi(argv[2]);uint64_t nn=uint64_t(w)*h;if(w<=0||h<=0||nn>INT32_MAX)throw runtime_error("invalid shape");int n=int(nn);uint32_t threshold=stoul(argv[3]);if(threshold<1)throw runtime_error("invalid threshold");
 auto z=readraw<float>(argv[4],n);auto dir=readraw<uint8_t>(argv[5],n);auto acc=readraw<uint32_t>(argv[6],n);
 const float nan=numeric_limits<float>::quiet_NaN(); vector<float> ref(n,nan); vector<uint8_t> state(n,0);vector<int> path;
 const int dr[]={0,1,1,1,0,-1,-1,-1},dc[]={1,1,0,-1,-1,-1,0,1};
 for(int i=0;i<n;i++){if(!isfinite(z[i])||dir[i]==255){state[i]=2;continue;}if(acc[i]>=threshold){state[i]=2;ref[i]=z[i];}}
 for(int i=0;i<n;i++){if(state[i]==2)continue;int j=i;path.clear();
  while(j>=0&&state[j]==0){state[j]=1;path.push_back(j);uint8_t code=dir[j];if(!code){j=-1;break;}int k=0;while(k<8&&code!=(1<<k))k++;if(k==8)throw runtime_error("invalid direction");int rr=j/w+dr[k],cc=j%w+dc[k];if(rr<0||rr>=h||cc<0||cc>=w)throw runtime_error("direction outside");int next=rr*w+cc;if(!isfinite(z[next])||acc[next]<=acc[j])throw runtime_error("routing invalid");j=next;}
  if(j>=0&&state[j]==1)throw runtime_error("cycle");
  float v=j>=0?ref[j]:nan;for(int k:path){ref[k]=v;state[k]=2;}
 }
 uint64_t good=0,negative=0,missing=0;
 for(int i=0;i<n;i++){if(!isfinite(z[i])){ref[i]=nan;continue;}if(!isfinite(ref[i])){missing++;continue;}float d=z[i]-ref[i];if(d<0){negative++;ref[i]=nan;}else{ref[i]=d;good++;}}
 ofstream f(argv[7],ios::binary);f.write((char*)ref.data(),nn*sizeof(float));if(!f)throw runtime_error("write failed");
 cout<<"{\"valid_nonnegative\":"<<good<<",\"negative_raw_height\":"<<negative<<",\"no_downstream_channel\":"<<missing<<"}\n";
 return 0;
}catch(const exception&e){cerr<<e.what()<<'\n';return 1;}}
