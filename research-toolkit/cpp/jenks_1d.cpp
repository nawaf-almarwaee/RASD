// Exact fixed-k one-dimensional within-class SSE minimization, sorted input.
// Reads values on stdin; outputs the upper endpoint of each of the first k-1 classes.
#include <algorithm>
#include <cmath>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>
using namespace std;
int main(int argc,char**argv){
 int k=argc>1?stoi(argv[1]):5;vector<long double>x;long double z;
 while(cin>>z)x.push_back(z);sort(x.begin(),x.end());int n=x.size();
 if(n<k||k<2)return 2;
 vector<long double>s(n+1),q(n+1);
 for(int i=0;i<n;i++){long double v=x[i]-x[0];s[i+1]=s[i]+v;q[i+1]=q[i]+v*v;}
 auto cost=[&](int a,int b){auto d=s[b]-s[a];return max((long double)0,q[b]-q[a]-d*d/(b-a));};
 long double inf=numeric_limits<long double>::infinity();
 vector<long double>prev(n+1,inf),cur(n+1,inf);prev[0]=0;
 vector<vector<int>>back(k+1,vector<int>(n+1,-1));
 for(int c=1;c<=k;c++){
  fill(cur.begin(),cur.end(),inf);
  function<void(int,int,int,int)>solve=[&](int l,int r,int pl,int pr){
   if(l>r)return;int m=(l+r)/2,best=-1;
   for(int a=max(c-1,pl);a<=min(pr,m-1);a++){
    auto t=prev[a]+cost(a,m);if(t<cur[m]){cur[m]=t;best=a;}
   }
   if(best<0)return;back[c][m]=best;solve(l,m-1,pl,best);solve(m+1,r,best,pr);
  };solve(c,n,c-1,n-1);swap(cur,prev);
 }
 vector<long double>breaks;int end=n;
 for(int c=k;c>1;c--){int a=back[c][end];if(a<=0)return 3;breaks.push_back(x[a-1]);end=a;}
 reverse(breaks.begin(),breaks.end());cout<<setprecision(17);for(auto b:breaks)cout<<b<<"\n";
}
