#include <stdio.h>
#include <string.h>
#include <math.h>
#include <stdlib.h>
#include <sys/mman.h>
static uint64_t S=88172645463325252ull; static uint64_t R(){S^=S<<13;S^=S>>7;S^=S<<17;return S;}
static int bad; 
#define SAY(...) do{ if(bad++<20) printf(__VA_ARGS__); }while(0)
static double rd(){ switch(R()%6){ case 0: return (double)(int64_t)R(); case 1: return (int64_t)(R()%2001)-1000; case 2: return 0; case 3: {uint64_t v=R(); double d; memcpy(&d,&v,8); return d;} case 4: return (R()%1000000)/1024.0; default: return -(double)(R()%99999)/7; } }
static float rf(){ if(R()%4==0){uint32_t v=R(); float d; memcpy(&d,&v,4); return d;} return (float)((int64_t)(R()%20001)-10000)/16; }
static int same(double a,double b){ return (a!=a&&b!=b)||memcmp(&a,&b,8)==0; }
static int samef(float a,float b){ return (a!=a&&b!=b)||memcmp(&a,&b,4)==0; }
int main(){
  unsigned char*p=mmap(0,(sizeof IMAGE+4095)&~4095ul,3,0x22,-1,0); memcpy(p,IMAGE,sizeof IMAGE); __builtin___clear_cache(p,p+sizeof IMAGE); mprotect(p,(sizeof IMAGE+4095)&~4095ul,5);
#define FN(r,name,...) r(*name)(__VA_ARGS__)=(void*)(p+AT_##name)
  FN(uint32_t,square,uint64_t); FN(int64_t,pick,uint64_t); FN(uint64_t,digits,uint64_t); FN(uint64_t,count_up,uint64_t*,uint64_t,uint64_t,uint64_t);
  FN(uint32_t,shares,uint32_t*,uint32_t); FN(uint64_t,try_add,uint64_t*,uint64_t,uint64_t,uint64_t,uint64_t); FN(double,dot,double*,double*,uint64_t);
  FN(double,mix,double,double,int64_t,uint64_t,float); FN(int64_t,whole,double); FN(uint32_t,bits,float); FN(uint64_t,compares,double,double); FN(float,single,float,float,float*); FN(double,chain,double,double,int64_t,float);
  static uint64_t big[3]={1,-1ull,3}; static int16_t small[3]={-5,300,7};
  for(int i=0;i<10;i++) if(square(i)!=i*i) SAY("square %d\n",i);
  for(uint64_t i=0;i<9;i++) if(pick(i)!=(i<3?(int64_t)(big[i]+small[i]):0)) SAY("pick %d\n",(int)i);
  for(int t=0;t<200000;t++){
    uint64_t v=R()>>(R()%64),w=0,x=v; while(x){w+=(x%10)*(x%10);x/=10;} if(digits(v)!=w) SAY("digits %lu %lu %lu\n",v,w,digits(v));
    uint64_t c[4]={R(),R(),R(),R()}; int i=R()%4; uint64_t o=c[i],b=R(); if(count_up(c,4,i,b)!=o||c[i]!=o+b) SAY("count_up\n"); o=c[i]; if(try_add(c,4,i,b,3)!=1||c[i]!=o+b) SAY("try_add\n"); if(try_add(c,4,i,b,0)!=0||c[i]!=o+b) SAY("try_add 0\n");
    uint32_t a[8],e[8]; for(int k=0;k<8;k++)a[k]=R(); if(R()&1)a[5]=7; memcpy(e,a,32); uint32_t y=R(),r=shares(a,y),q=e[4]+e[5]+e[7]; e[0]+=1;e[1]|=y;e[2]&=y;e[3]^=y;e[4]=y;if(e[5]==7)e[5]=y;e[6]=y;e[7]=9; if(r!=q||memcmp(a,e,32)) SAY("shares %u %u\n",r,q);
    double f=rd(),g=rd(); int64_t k=(int64_t)R()>>(R()%64); uint64_t n=R()>>(R()%64); float h=rf();
    { double x=f+g,y=f-x; x=g/y; double z=k; z=x-z; double u=n; u=u*0.1; z=z+u; double gg=h; z=gg-z; z=1.5-z; if(!(z<100.25)) z=sqrt(z); z=fabs(z); double m=mix(f,g,k,n,h); if(!same(m,z)) SAY("mix %a %a %ld %lu %a : %a %a\n",f,g,k,n,h,m,z); }
    { double a=g,b=f; uint64_t n=3; double x=a+b,y=a-x; x=b/y; double z=k; z=x-z; double u=n; u=u*0.1; z=z+u; double gg=h; z=gg-z; z=1.5-z; if(!(z<100.25)) z=sqrt(z); z=fabs(z); double m=chain(f,g,k,h); if(!same(m,z)) SAY("chain\n"); }
    if(f==f&&fabs(f)<9e18&&whole(f)!=(int64_t)f) SAY("whole %a\n",f); { uint32_t v; memcpy(&v,&h,4); if(bits(h)!=v) SAY("bits\n"); }
    if(R()%5==0) g=f; { uint64_t r=0; if(!(f<g))r+=1; if(!(f<=g))r+=2; if(!(f>g))r+=4; if(!(f>=g))r+=8; if(!(f==g))r+=16; if(!(f!=g))r+=32; if(compares(f,g)!=r) SAY("compares %a %a %lu %lu\n",f,g,compares(f,g),r); }
    { float a=h,b=rf(),m[4]; volatile float x=a*b,s=x; x=x-0.1f; volatile float y=s; y=x/y; y=y+a; float z=single(a,b,m); if(!samef(z,y)||!samef(m[1],s)||m[2]!=3.25f) SAY("single %a %a : %a %a\n",a,b,z,y); }
    double A[9],B[9],s=0; int l=R()%9; for(int i=0;i<l;i++){A[i]=rd();B[i]=rd();s+=A[i]*B[i];} if(!same(dot(A,B,l),s)) SAY("dot\n");
  }
  printf("%d wrong\n",bad); return bad!=0; }
