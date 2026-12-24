#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
static uint64_t S=88172645463325252ull; static uint64_t R(){S^=S<<13;S^=S>>7;S^=S<<17;return S;}
static char said[9]; static int seen[7]; static int logd(const char*p,uint64_t n){memcpy(said,p,n);said[n]=0;return -(int)n;}
static uint64_t nextd(uint64_t l){uint64_t x=R()%l;seen[x]++;return x;} static double blend(double a,uint64_t k,double b){return a-b*k;}
int main(){ unsigned char*p=mmap(0,65536,3,0x22,-1,0); memcpy(p,IMAGE,sizeof IMAGE); __builtin___clear_cache(p,p+sizeof IMAGE); mprotect(p,65536,5);
 void*h[3]={logd,nextd,blend}; int bad=0;
#define FN(r,name,...) r(*name)(__VA_ARGS__)=(void*)(p+AT_##name)
 FN(int,greet,void*); FN(uint64_t,roll,void*,uint32_t*,uint64_t,uint64_t); FN(double,swapped,void*,double,double,uint64_t); FN(double,turned,double,double,float,uint64_t,uint64_t);
 if(greet(h)!=-5||strcmp(said,"hello")) bad++,printf("greet %s\n",said);
 for(int t=0;t<1000;t++){ uint32_t a[7]={0}; memset(seen,0,sizeof seen); uint64_t n=1+R()%7,k=R()%50; if(roll(h,a,n,k)!=k||memcmp(a,seen,28)) bad++,printf("roll\n");
  double x=(int)(R()%999),y=(int)(R()%999)/8.0; uint64_t m=R()%99,q=R(); float c=2.5; if(swapped(h,x,y,m)!=y-x*m+1) bad++,printf("swapped\n"); double w=y-x; w+=c; w+=(double)(m-q); if(turned(x,y,c,q,m)!=w) bad++,printf("turned\n"); }
 printf("%d wrong\n",bad); return bad!=0; }
