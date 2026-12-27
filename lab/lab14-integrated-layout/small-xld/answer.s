.text
.globl answer
answer:
lea 3(%rdi,%rdi),%eax
ret
.section .note.GNU-stack,"",@progbits
