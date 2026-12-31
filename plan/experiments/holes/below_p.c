#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include "a.h"
int main(){int n=1024;char*m=mmap(0,8192,3,34,-1,0);munmap(m+4096,4096);uint32_t*a=(void*)m;for(int i=0;i<n;i++)a[i]=i;printf("whole %lu\n",sum_links(a,n));fflush(stdout);printf("second half %lu\n",sum_links_part(a,512,1024));}
