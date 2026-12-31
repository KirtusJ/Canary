#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
uint64_t pick(const uint8_t*,const uint8_t*); uint64_t contra(const uint8_t*,uint64_t); uint64_t clock_of_host(void){return 7;}
int main(int c,char**v){uint8_t*p=mmap(0,8192,3,34,-1,0);munmap(p+4096,4096);uint8_t*a=p+4092;a[0]=1;
 static char s[6000];memset(s,'x',5999);
 if(c>1){printf("contra: ");fflush(stdout);printf("%lu\n",contra(a,1<<20));}
 printf("pick: ");fflush(stdout);printf("%lu\n",pick((uint8_t*)s,a));}
