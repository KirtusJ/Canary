#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
uint64_t walk32(uint32_t*,uint32_t*,size_t,uint32_t);
uint64_t sum_links_part(const uint32_t*,size_t,size_t);
int main(int c,char**v){
  uint8_t*m=mmap(0,1<<20,3,34,-1,0); munmap(m+(1<<20)-65536,65536);           /* the program's memory, then nothing */
  uint8_t*place=m+(1<<20)-65536-8000;
  if(c>1) memset(place,'a',4000);                                             /* step 1: pool text u8[4000] lives here */
  uint64_t s=walk32((void*)place,(void*)(place+4000),1000,0);                 /* step 2: pool list u32[1000] below 1000 begins here */
  printf("walk returned %lu\n",s); }
