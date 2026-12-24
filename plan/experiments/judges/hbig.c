#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
uint64_t holds(const uint64_t*,uint64_t*,const uint64_t*);
int main(int n_,char**a_){ FILE*f=fopen(a_[1],"rb"); fseek(f,0,2); long n=ftell(f); rewind(f); uint64_t*v=malloc(n); if(fread(v,1,n,f)!=(size_t)n) return 9; long rec=1+9*24+18, k=n/8/rec, bad=0, yes=0, false_=0, missed=0; 
 static uint64_t sums[6144], acc[514]; 
 for(long i=0;i<k;i++){ uint64_t*r=v+i*rec; memcpy(sums,r+1,9*24*8); uint64_t g=holds(sums,acc,r+1+216); yes+=g; if(g!=r[0]) bad++; if(g>r[0]) false_++; if(g<r[0]) missed++; for(int j=0;j<514;j++) if(acc[j]) {puts("not clean");return 1;} }
 struct timespec a,b; clock_gettime(CLOCK_MONOTONIC,&a); uint64_t s=0; for(int z=0;z<20;z++) for(long i=0;i<4000;i++) s+=holds(v+i*rec+1,acc,v+i*rec+217); clock_gettime(CLOCK_MONOTONIC,&b);
 printf("%ld cases, %ld accepted, %ld FALSE ones accepted, %ld true ones refused; %.0f ns each\n",k,yes,false_,missed,((b.tv_sec-a.tv_sec)*1e9+b.tv_nsec-a.tv_nsec)/80000); return bad!=0; }
