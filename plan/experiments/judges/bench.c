#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
#define D(p) void p##clear(uint32_t*,size_t); uint64_t p##sum(const uint32_t*,size_t); size_t p##find(const uint8_t*,size_t,uint8_t); size_t p##count(const uint8_t*,size_t,uint8_t); size_t p##below(const uint32_t*,size_t,uint32_t); size_t p##digits(uint64_t,uint8_t*);
D() D(g2_) D(g3_) D(c2_) D(c3_)
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e9+t.tv_nsec;}
static uint32_t *a; static uint8_t *b; static uint64_t *q; volatile uint64_t sink;
#define ARMS 5
static const char*arm[]={"rows","gcc -O2","gcc -O3","clang -O2","clang -O3"};
#define PICK(f) ((__typeof__(&f)[]){f,g2_##f,g3_##f,c2_##f,c3_##f})
int main(void){
  a=aligned_alloc(64,1<<20); b=(uint8_t*)a+3; q=malloc(8*4096);
  for(int i=0;i<4096;i++) q[i]=((uint64_t)rand()<<33^(uint64_t)rand()<<11^rand())>>(rand()%64);
  size_t sizes[]={16,256,4096,16384};
  const char*names[]={"clear","sum","find","count","below","digits"};
  for(int f=0;f<6;f++) for(int s=0;s<4;s++){ size_t n=sizes[s]; if(f==5&&s) continue;
    double best[ARMS]; uint64_t res[ARMS];
    for(int i=0;i<ARMS;i++)best[i]=1e18;
    for(size_t i=0;i<1<<18;i++)a[i]= f==4? i*7 : (rand()&0x7f7f7f7f);
    uint32_t keys[1024]; for(int i=0;i<1024;i++)keys[i]=rand()%(7*n+3);
    size_t reps=(1<<20)/(n+64)+16; 
    for(int round=0;round<15;round++)for(int k=0;k<ARMS;k++){ uint64_t r=0; double t=now();
      for(size_t i=0;i<reps;i++) switch(f){
        case 0: PICK(clear)[k](a+ (1<<17),n); break;
        case 1: r+=PICK(sum)[k](a,n); break;
        case 2: r+=PICK(find)[k](b,n,0xff); break;
        case 3: r+=PICK(count)[k](b,n,0x55); break;
        case 4: r+=PICK(below)[k](a,n,keys[i&1023]); break;
        case 5: { uint8_t o[24]; r+=PICK(digits)[k](q[i&4095],o)+o[0]; } }
      t=(now()-t)/reps; if(t<best[k])best[k]=t; res[k]=r; sink=r; }
    for(int k=1;k<ARMS;k++) if(res[k]!=res[0]) {printf("DIFFERENT %s %d\n",names[f],k);}
    printf("%-7s %6zu ",names[f],f==5?0:n); for(int k=0;k<ARMS;k++)printf(" %s %8.1f",arm[k],best[k]); double m=best[1]; for(int k=2;k<ARMS;k++) if(best[k]<m)m=best[k]; printf("   best C / rows %.2f\n",m/best[0]);
  }
}
