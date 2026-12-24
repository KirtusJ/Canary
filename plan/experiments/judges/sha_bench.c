#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <time.h>
const uint32_t K[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
void block(uint32_t*,const uint32_t*,uint32_t*);
#define X(n) void n(uint32_t*,const uint32_t*);
X(g2)X(g3)X(c2)X(c3)
static uint32_t m[128]; static void rows(uint32_t*s,const uint32_t*d){block(s,d,m);}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e9+t.tv_nsec;}
int main(void){memcpy(m+64,K,256); void(*f[])(uint32_t*,const uint32_t*)={rows,g2,g3,c2,c3};const char*n[]={"rows","gcc -O2","gcc -O3","clang -O2","clang -O3"};
 uint32_t d[16*64],s[5][8];for(int i=0;i<16*64;i++)d[i]=rand()*2u+rand()%2; for(int j=0;j<5;j++)for(int i=0;i<8;i++)s[j][i]=i*0x1234567;
 double b[5]={1e18,1e18,1e18,1e18,1e18};for(int r=0;r<400;r++)for(int j=0;j<5;j++){double t=now();for(int i=0;i<64;i++)f[j](s[j],d+16*i);t=now()-t;if(t<b[j])b[j]=t;}
 for(int j=0;j<5;j++)printf("%-10s %6.1f ns a block, %s\n",n[j],b[j]/64,memcmp(s[j],s[1],32)?"WRONG":"right"); return 0;}
