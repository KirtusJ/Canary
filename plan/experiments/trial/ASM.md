# x86-64 assembly for a checker

Write each function in a file NAME.s in GNU assembler syntax with `.intel_syntax noprefix`, code only (no data, no other
sections, no calls, no labels outside). System V calling convention: inputs in rdi, rsi, rdx, rcx, r8, r9, result in rax;
rbx, rbp, r12 to r15 and rsp must be given back unchanged. What stands above a 32-bit input in its register is not defined.
Instructions up to SSE4.2, BMI and POPCNT.

Afterwards a checker follows the machine code and accepts it only if it can show, for every input the head allows, that all
memory accesses are inside the arrays and that the function ends. It learns from comparisons: after `cmp rcx, rsi; jae out`
it knows rcx < rsi. It finds loop rules itself, best when loops count up with an index and compare with below or above-or-equal.
It says where it failed and what it could not show.

The heads: an input without a type, like n, is `size`: a full 64-bit number. Arrays are `read T[count]` or `write T[count]` (write includes reading), and count is in elements.
`write u32[n] below n`: every element is and must stay below n, so an element can be used as an index unchecked. Such an array
may only be written, one element at a time, with numbers the checker can show to be below. `needs` holds at the start,
`gives` has to be shown for the result.
