.intel_syntax noprefix
crc32:
    mov eax, 0xffffffff
    xor rcx, rcx
loop:
    cmp rcx, rsi
    jae done
    movzx edx, byte ptr [rdi+rcx]
    xor eax, edx
    mov r8d, 8
bit:
    mov r9d, eax
    and r9d, 1
    neg r9d
    and r9d, 0xedb88320
    shr eax, 1
    xor eax, r9d
    dec r8d
    jnz bit
    inc rcx
    jmp loop
done:
    not eax
    ret
