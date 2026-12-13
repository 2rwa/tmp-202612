// SPDX-License-Identifier: GPL-3.0-only
// MT4 geometry adapted from d-br/tools/mt4-mesh-test/main.cpp @ 2e359d99462bc1330bac76e9ff4614716dce8388.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
using namespace std;
constexpr double ri=24.015143514319156,ro=58.118201704080306,T=.0001333,pi=3.14159265358979323846,tau=2*pi;
constexpr int sectors=2297888,sb=38688,N=65536,B=32768;
constexpr int64_t totalT=int64_t(sectors)*sb;
struct Geo{
 vector<double>A=vector<double>(N+1),H=vector<double>(N+1);
 double dr=(ro-ri)/N,b;
 Geo(){for(int i=0;i<N;i++){double x=(i+.5)/N,v=dr/(1+x*(4.2513447462346762e-5+x*(-8.96041008950016e-5+x*5.4740005378760548e-5)));A[i+1]=A[i]+(ri+(i+.5)*dr)*v;H[i+1]=H[i]+v;}b=A[N]/(totalT*T);}
 double idx(const vector<double>&v,double x)const{if(x<=0)return 0;if(x>=v.back())return N;auto i=upper_bound(v.begin(),v.end(),x)-v.begin()-1;return i+(x-v[i])/(v[i+1]-v[i]);}
 double val(const vector<double>&v,double u)const{int i=min(N-1,int(u));return v[i]+(u-i)*(v[i+1]-v[i]);}
 pair<double,double> at(double t)const{double u=idx(A,t*T*b);return {ri+u*dr,val(H,u)/b};}
 double radius(double a)const{return ri+idx(H,a*b)*dr;}
 double channel(double a)const{return val(A,idx(H,a*b))/(b*T);}
 double end()const{return H.back()/b;}
};
const char* glyph(char c){
 switch(c){
 case '0':return "0E11131519110E";case '1':return "040C040404040E";case '2':return "0E11010204081F";case '3':return "1E01010E01011E";case '4':return "02060A121F0202";case '5':return "1F10101E01011E";case '6':return "0610101E11110E";case '7':return "1F010204080808";case '8':return "0E11110E11110E";case '9':return "0E11110F01010C";case '.':return "00000000000C0C";case '-':return "0000001F000000";
 case 'N':return "11191513111111";case 'A':return "0E11111F111111";case 'U':return "1111111111110E";case 'T':return "1F040404040404";case 'I':return "0E04040404040E";case 'L':return "1010101010101F";case 'S':return "0F10100E01011E";case 'M':return "111B1515111111";default:return "00000000000000";}
}
int hex(char c){return c<='9'?c-'0':c-'A'+10;}
struct Text{
 double a,x,y,cell;string s;
 double endx()const{return x+6*s.size()*cell;}
 double endy()const{return y+7*cell;}
 bool pixel(double r,double theta)const{double d=theta-a,u=r*cos(d),v=r*sin(d);if(u<x||u>=endx()||v<y||v>=endy())return false;int col=int((u-x)/cell),row=int((v-y)/cell);if(col%6==5||col/6>=int(s.size())||row>=7)return false;auto g=glyph(s[col/6]);int bits=hex(g[row*2])*16+hex(g[row*2+1]);return bits&(16>>(col%6));}
};
struct Interval{double lo,hi;int text;};
struct Writer{
 Geo g;array<double,72>w{};vector<Text>labels;vector<Interval> intervals;array<int,B>pos{};array<array<uint8_t,2048>,16> masks{};
 Writer(){
  for(int i=0;i<72;i++){w[i]=pow(.9,i);char s[32];snprintf(s,sizeof s,"%.6f MM",w[i]);labels.push_back({i*tau/72,49,.72,.12,s});}
  labels.push_back({182.5*pi/180,27.5,-1.05,.30,"NAUTILUS-01"});
  const int seeds[]={1,0x5500,2,0x2a00,4,0x5400,8,0x2800,0x10,0x5000,0x20,0x2001,0x40,0x4002,0x80,5};
  for(int k=0;k<16;k++){unsigned v=seeds[k];for(auto &z:masks[k]){z=v&255;for(int j=0;j<8;j++)v=((v<<1)|(((v>>14)^(v>>10))&1))&0x7fff;}}
  for(int i=0;i<B;i++){int d=12+i%2048,k=(i/2048*13+d/172)*182+d%172;pos[i]=k/91*1488+32+k%91*16+8;}
  if(!is_sorted(pos.begin(),pos.end()))throw runtime_error("payload map not sorted");
 }
 bool line(double r,double a)const{double q=remainder(a,tau);int k=int(llround(q*72/tau));int i=(k+72)%72;return abs(r*sin(q-k*tau/72))<w[i]/2;}
 bool scalar(double r,double a)const{if(line(r,a))return true;for(auto &l:labels)if(l.pixel(r,a))return true;return false;}
 void add(double lo,double hi,int label){lo=max(0.,lo);hi=min(g.end(),hi);if(lo<hi)intervals.push_back({g.channel(lo),g.channel(hi),label});}
 void prepare(){
  intervals.reserve(5000000);
  for(int turn=-1;turn<=int(g.end()/tau)+1;turn++){
   for(int i=0;i<72;i++){
    double a=turn*tau+i*tau/72;if(a<-.03||a>g.end()+.03)continue;
    double h=w[i]/2,r=g.radius(a),lo=a-asin(h/r),hi=a+asin(h/r);
    // Refine each edge at its own spiral radius, not the ray centre.
    for(int j=0;j<3;j++){lo=a-asin(h/g.radius(lo));hi=a+asin(h/g.radius(hi));}
    add(lo,hi,-1);
   }
   for(int i=0;i<int(labels.size());i++){
    auto &l=labels[i];double a=turn*tau+l.a;if(a<-.1||a>g.end()+.1)continue;
    double r=g.radius(a),margin=.003;
    // Conservative polar bounds of the rectangle, including spiral radius variation.
    if(r<l.x-margin||r>hypot(l.endx(),max(abs(l.y),abs(l.endy())))+margin)continue;
    double low=min(asin(l.y/(r-margin)),asin(l.y/(r+margin)));
    double high=max(asin(l.endy()/(r-margin)),asin(l.endy()/(r+margin)));
    add(a+low,a+high,i);
   }
  }
  sort(intervals.begin(),intervals.end(),[](auto a,auto b){return a.lo<b.lo;});
  for(size_t i=1;i<intervals.size();i++)if(intervals[i-1].hi>intervals[i].lo)throw runtime_error("overlapping candidate intervals");
  cerr<<"INTERVALS "<<intervals.size()<<endl;
 }
 void block(int lba,uint8_t*out)const{
  memset(out,0x92,B);double base=double(lba)*sb;
  auto it=lower_bound(intervals.begin(),intervals.end(),base+pos.front(),[](const Interval&v,double t){return v.hi<=t;});
  for(;it!=intervals.end()&&it->lo<=base+pos.back();++it){
   int lo=lower_bound(pos.begin(),pos.end(),it->lo-base)-pos.begin();
   int hi=lower_bound(pos.begin(),pos.end(),it->hi-base)-pos.begin();
   if(it->text<0){memset(out+lo,0xA5,hi-lo);continue;}
   for(int i=lo;i<hi;i++){auto [r,a]=g.at(base+pos[i]);if(labels[it->text].pixel(r,remainder(a-labels[it->text].a,tau)+labels[it->text].a))out[i]=0xA5;}
  }
  auto &m=masks[(lba>>4)&15];for(int i=0;i<B;i++)out[i]^=m[i%2048];
 }
 void test()const{
  array<uint8_t,B>buf{};size_t tested=0,ink=0;
  // Compare the actual optimized output with independent physical-coordinate membership.
  vector<int> blocks={0,sectors-16};
  for(double r:{24.1,28.,33.,40.,47.,49.5,52.,56.,58.})for(int i:{0,1,18,35,36,54,59,60,66,71}){
   double a=(r-ri)/(ro-ri)*g.end();a=floor(a/tau)*tau+i*tau/72;
   for(double d:{0.,.02}){int l=int(g.channel(a+d)/sb/16)*16;if(l>=0&&l<=sectors-16)blocks.push_back(l);}
  }
  for(int l:blocks){block(l,buf.data());auto&m=masks[(l>>4)&15];for(int i=0;i<B;i+=1){auto[r,a]=g.at(double(l)*sb+pos[i]);double theta=remainder(a,tau);bool expected=line(r,a);if(!expected){int k=int(floor((theta<0?theta+tau:theta)*72/tau))%72;auto&z=labels[k];expected=z.pixel(r,remainder(theta-z.a,tau)+z.a);auto&title=labels.back();expected=expected||title.pixel(r,remainder(theta-title.a,tau)+title.a);}uint8_t q=buf[i]^m[i%2048];if(q!=(expected?0xa5:0x92))throw runtime_error("scalar mismatch lba="+to_string(l)+" i="+to_string(i));tested++;ink+=expected;}}
  if(!ink)throw runtime_error("empty test");cerr<<"SELFTEST_PASS payload="<<tested<<" ink="<<ink<<endl;
 }
};
int main(int argc,char**argv){try{
 if(argc!=2)throw runtime_error("usage: nautilus OUTPUT.iso");Writer w;w.prepare();w.test();
 int fd=open(argv[1],O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)throw runtime_error("open failed");vector<uint8_t> buf(256*B);
 for(int l=0;l<sectors;l+=4096){int n=min(256,(sectors-l)/16);
 #pragma omp parallel for schedule(static)
 for(int j=0;j<n;j++)w.block(l+j*16,buf.data()+j*B);
 size_t left=size_t(n)*B;auto p=buf.data();while(left){ssize_t k=write(fd,p,left);if(k<=0)throw runtime_error("write failed");p+=k;left-=k;}
 if(l%65536==0)cerr<<"GENERATE "<<l<<"/"<<sectors<<endl;
 }
 if(fsync(fd)||close(fd))throw runtime_error("sync failed");cout<<"NAUTILUS_ISO_READY "<<int64_t(sectors)*2048<<endl;
 }catch(exception&e){cerr<<e.what()<<endl;return 1;}}
