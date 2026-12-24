#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <unistd.h>
#include <sys/wait.h>
#include "a.h"
static void run(const char*w,void(*f)(void)){fflush(stdout);if(!fork()){f();printf("  returned\n");fflush(stdout);_exit(0);}int s;wait(&s);printf("%s: %s %d\n",w,WIFSIGNALED(s)?"signal":"exit",WIFSIGNALED(s)?WTERMSIG(s):WEXITSTATUS(s));}
static void alias(void){uint32_t a[4]={0,1,2,3};two(a,a,4,0xffffffffu);}
static void apart(void){uint32_t a[4]={0,1,2,3},b[4];two(a,b,4,0xffffffffu);}
static void z(void){uint32_t a[1]={0};zero(a,0x4141414141410000ull);}
static void whole(void){uint32_t*a=malloc(4*4096*16);int n=4096*16;for(int i=0;i<n;i++)a[i]=n-1-i;printf("  %lu",sum_links(a,n));}
static void part(void){uint32_t*a=malloc(4*4096*16);int n=4096*16;for(int i=0;i<n;i++)a[i]=n-1-i;printf("  last quarter reads next[from + next[i]], up to element %d of %d:",3*n/4+n-1,n);fflush(stdout);printf(" %lu",sum_links_part(a,3*n/4,n));}
int main(void){run("two(a,b)",apart);run("two(a,a)",alias);run("zero",z);run("sum_links whole",whole);run("sum_links_part last quarter",part);}
