#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/mman.h>
typedef uint64_t u;
static u S=88172645463325252ull; static u R(void){S^=S<<13;S^=S>>7;S^=S<<17;return S*0x2545F4914F6CDD1Dull>>8;}
static uint8_t*page(int k){static uint8_t*p[4];if(!p[k]){p[k]=mmap(0,1<<20,3,34,-1,0);mprotect(p[k]+(1<<20)-65536,65536,0);}return p[k]+(1<<20)-65536;}
#define END(k,T,n) ((T*)(page(k)-(n)*sizeof(T)))
#ifdef T_reverse
void reverse(uint32_t*,size_t);
static int one(int i){size_t n=i%70;uint32_t*a=END(0,uint32_t,n),b[70];for(size_t j=0;j<n;j++)a[j]=b[n-1-j]=R();reverse(a,n);return !memcmp(a,b,4*n);}
#elif defined T_largest
int64_t largest(const int32_t*,size_t);
static int one(int i){size_t n=1+i%70;int32_t*a=END(0,int32_t,n);int64_t m=INT64_MIN;int s=R()%33;for(size_t j=0;j<n;j++){a[j]=(int32_t)R()>>s;if(i%3==0)a[j]=-abs(a[j]);if(a[j]>m)m=a[j];}return largest(a,n)==m;}
#elif defined T_merge
void merge(const uint32_t*,size_t,const uint32_t*,size_t,uint32_t*);
static int cmp(const void*a,const void*b){uint32_t x=*(uint32_t*)a,y=*(uint32_t*)b;return (x>y)-(x<y);}
static int one(int i){size_t n=R()%40,m=R()%40;uint32_t*a=END(0,uint32_t,n),*b=END(1,uint32_t,m),*o=END(2,uint32_t,n+m),c[80];int s=R()%32;for(size_t j=0;j<n;j++)c[j]=a[j]=(uint32_t)R()>>s;for(size_t j=0;j<m;j++)c[n+j]=b[j]=(uint32_t)R()>>s;qsort(a,n,4,cmp);qsort(b,m,4,cmp);qsort(c,n+m,4,cmp);merge(a,n,b,m,o);return !memcmp(o,c,4*(n+m));}
#elif defined T_number
size_t number(const uint8_t*,size_t,u*);
static int one(int i){char t[64];int n;static const char*f[]={"18446744073709551615","18446744073709551616","18446744073709551619","99999999999999999999","","0","00000000000000000000000000000000000012","x1","9:","9/","36893488147419103232","55340232221128654848"};
 if(i<12)n=sprintf(t,"%s",f[i]);else{u v=R()>>R()%56;n=sprintf(t,"%s%lu%s",i%5?"":"000",(unsigned long)(v*(R()%3+1)),i%4==0?"7":i%4==1?" 5":"");if(i%7==0)n=sprintf(t,"%lu%lu",(unsigned long)R(),(unsigned long)(R()%100000));}
 unsigned __int128 v=0;int k=0,big=0;while(k<n&&t[k]>='0'&&t[k]<='9'){v=v*10+t[k]-'0';if(v>>64){big=1;}if(big)v=0;k++;}size_t want=big?0:k;uint8_t*a=END(0,uint8_t,n);memcpy(a,t,n);u*o=END(1,u,1);size_t g=number(a,n,o);return g==want&&(!want||*o==(u)v);}
#elif defined T_unlink
u unlink_(uint32_t*,size_t,uint32_t,uint32_t) __asm__("unlink");
static int one(int i){size_t n=1+R()%20;uint32_t*a=END(0,uint32_t,n),b[20],p[20];for(size_t j=0;j<n;j++)p[j]=j;for(size_t j=n-1;j>0;j--){size_t k=R()%(j+1);uint32_t t=p[j];p[j]=p[k];p[k]=t;}
 for(size_t s=0;s<n;){size_t l=1+R()%(n-s);if(i%3==0)l=n-s;for(size_t j=0;j<l;j++)a[p[s+j]]=p[s+(j+1)%l];s+=l;}memcpy(b,a,4*n);uint32_t h=R()%n,x=R()%n;u w=0;uint32_t c=h;for(size_t j=0;j<n;j++){if(b[c]==x){w=1;b[c]=b[x];b[x]=x;break;}c=b[c];}
 u g=unlink_(a,n,h,x);return g==w&&!memcmp(a,b,4*n);}
#elif defined T_crc32
uint32_t crc32(const uint8_t*,size_t);
static int one(int i){size_t n=i%50;uint8_t*a=END(0,uint8_t,n);uint32_t c=~0u;for(size_t j=0;j<n;j++){a[j]=R();c^=a[j];for(int k=0;k<8;k++)c=c>>1^(c&1?0xedb88320:0);}return crc32(a,n)==~c;}
#elif defined T_sum8
u sum8(const uint8_t*,size_t);
__attribute__((noinline,optimize("O1")))static u slow(const uint8_t*a,size_t n){u s=0;for(size_t i=0;i<n;i++)s+=a[i];return s;}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e9+t.tv_nsec;}
static int one(int i){size_t n=i%5000;uint8_t*a=END(0,uint8_t,n);for(size_t j=0;j<n;j++)a[j]=i%3?R():255;if(sum8(a,n)!=slow(a,n))return 0;
 if(i==4999&&!getenv("NOTIME")){a=END(0,uint8_t,4096);double x=1e18,y=1e18;volatile u s;for(int r=0;r<200;r++){double t=now();s=slow(a,4096);t=now()-t;if(t<x)x=t;t=now();s=sum8(a,4096);t=now()-t;if(t<y)y=t;}if(y*4>x){printf("only %.1f times as fast; ",x/y);return 0;}}return 1;}
#endif
int main(void){int bad=0,N=20000;for(int i=0;i<N;i++)if(!one(i)){if(!bad)printf("wrong answer in test %d; ",i);bad++;}if(bad)printf("%d of %d tests wrong\n",bad,N);else printf("all %d tests right\n",N);return bad!=0;}
