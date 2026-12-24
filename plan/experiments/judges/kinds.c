#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef uint64_t u; typedef unsigned __int128 w; typedef int64_t i;
u k1(u,u,u),k2(u,u,u),k3(uint32_t,uint32_t,uint32_t),k4(i,i,i),k5(uint8_t*,uint16_t*,int32_t*),k6(u,u,u);
static u c1(u a,u b,u c){u x=a+b,y=x-c,z;x=y&a;x|=b;x^=c;x*=y;y=x+300;y-=5;y&=0xff00ff;z=y<<3;x>>=7;return z^x;}
static u c2(u a,u b,u c){u x=a/b,y=a%c,z=b/c,v=c%b;x+=y;x^=z;return x+v;}
static u c3(uint32_t a,uint32_t b,uint32_t c){uint32_t x=a+b,y=x*c,z=y-a;z>>=3;x<<=5;return x^z;}
static u c4(i a,i b,i c){i x=0;if(!(a<b))x+=1;if(!(a<=c))x+=2;if(!(b>c))x+=4;if(!(b>=a))x+=8;if(a!=5)x+=16;i y=a<b?a:b;x^=y;y=c>=b?a:c;return (u)x+(u)y;}
static u c5(uint8_t*a,uint16_t*b,int32_t*c){u x=a[1],y=b[2],z=(i)c[3],n=x&7;b[n]=x;b[n+2]=777;a[n+1]=y;a[n]=9;c[n]=z;c[n+4]=y;c[n+5]=100000;u W=(i)c[n+8],v=b[n+1],t=a[n+3];x+=W;x^=v;return x+t;}
static u c6(u a,u b,u c){w pq=(w)a*b,rs=(w)b*c;pq+=rs;rs-=(w)b<<64|a;u p=pq,q=pq>>64,r=rs,s=rs>>64;p^=q;p^=r;p^=s;s=c&63;u t=a>>s;t^=p;t+=b<<s;t^=(u)((w)a*b>>64);return t+__builtin_ctzll(c);}
static u R(void){static u s=88172645463325252ull;s^=s<<13;s^=s>>7;s^=s<<17;return s>>(s&63);}
int main(void){long bad=0;for(int n=0;n<300000;n++){u a=R(),b=R(),c=R()|(n&1);if(!b)b=1;if(!c)c=1;if(n%7==0)a=5;
 bad+=k1(a,b,c)!=c1(a,b,c);bad+=k2(a,b,c)!=c2(a,b,c);bad+=k3(a,b,c)!=c3(a,b,c);bad+=k4(a<<7,b,c<<3)!=c4(a<<7,b,c<<3);bad+=k4(n%3,n%5,n%4)!=c4(n%3,n%5,n%4);bad+=k6(a,b,c)!=c6(a,b,c);
 uint8_t A[2][16];uint16_t B[2][16];int32_t C[2][16];for(int j=0;j<16;j++){A[0][j]=A[1][j]=R();B[0][j]=B[1][j]=R();C[0][j]=C[1][j]=R();}
 bad+=k5(A[0],B[0],C[0])!=c5(A[1],B[1],C[1]);bad+=memcmp(A[0],A[1],16)||memcmp(B[0],B[1],32)||memcmp(C[0],C[1],64);}
 printf("%ld wrong\n",bad);return bad!=0;}
