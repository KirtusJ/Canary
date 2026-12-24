#include <stdint.h>
#define R(x,n) (x>>n|x<<(32-n))
extern const uint32_t K[64];
void P(uint32_t *s, const uint32_t *d) { uint32_t w[64]; for (int i=0;i<16;i++) w[i]=__builtin_bswap32(d[i]); for (int i=16;i<64;i++){uint32_t a=w[i-15],b=w[i-2];w[i]=w[i-16]+(R(a,7)^R(a,18)^a>>3)+w[i-7]+(R(b,17)^R(b,19)^b>>10);}
 uint32_t a=s[0],b=s[1],c=s[2],e=s[3],f=s[4],g=s[5],h=s[6],j=s[7];
 for (int i=0;i<64;i++){uint32_t t=j+(R(f,6)^R(f,11)^R(f,25))+(((g^h)&f)^h)+K[i]+w[i],u=(R(a,2)^R(a,13)^R(a,22))+((a&b)|(c&(a|b)));j=h;h=g;g=f;f=e+t;e=c;c=b;b=a;a=t+u;}
 s[0]+=a;s[1]+=b;s[2]+=c;s[3]+=e;s[4]+=f;s[5]+=g;s[6]+=h;s[7]+=j; }
