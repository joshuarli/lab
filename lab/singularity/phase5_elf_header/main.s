.text
.globl _start
_start:
mov $20,%edi
call answer
mov %eax,%edi
mov $60,%eax
syscall
.section .note.GNU-stack,"",@progbits
