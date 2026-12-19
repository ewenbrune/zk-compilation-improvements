.file 1 "/home/javier/main.c"
  .globl crypto_auth_keygen
  .text
crypto_auth_keygen:
  push %rbp
  mov %rsp, %rbp
  sub $16, %rsp
  mov %rdi, -8(%rbp)
  .loc 1 40
  .loc 1 40
  .loc 1 40
  .loc 1 40
  lea crypto_auth_KEYBYTES(%rip), %rax
  movsxd (%rax), %rax
  push %rax
  .loc 1 40
  lea -8(%rbp), %rax
  mov (%rax), %rax
  push %rax
  pop %rdi
  pop %rsi
  mov $0, %rax
  call randombytes_buf
.L.return.crypto_auth_keygen:
  mov %rbp, %rsp
  pop %rbp
  ret
  .globl crypto_auth_verify
  .text
crypto_auth_verify:
  mov $0, %rax
  ret
  push %rbp
  mov %rsp, %rbp
  sub $32, %rsp
  mov %rdi, -8(%rbp)
  mov %rsi, -16(%rbp)
  mov %rdx, -24(%rbp)
  mov %rcx, -32(%rbp)
  .loc 1 34
  .loc 1 34
  .loc 1 34
  .loc 1 34
  .loc 1 34
  lea -32(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 34
  lea -24(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 34
  lea -16(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 34
  lea -8(%rbp), %rax
  mov (%rax), %rax
  push %rax
  pop %rdi
  pop %rsi
  pop %rdx
  pop %rcx
  mov $0, %rax
  call crypto_auth_hmacsha512256_verify
  jmp .L.return.crypto_auth_verify
.L.return.crypto_auth_verify:
  mov %rbp, %rsp
  pop %rbp
  ret
  .globl crypto_auth
  .text
crypto_auth:
  push %rbp
  mov %rsp, %rbp
  sub $32, %rsp
  mov %rdi, -8(%rbp)
  mov %rsi, -16(%rbp)
  mov %rdx, -24(%rbp)
  mov %rcx, -32(%rbp)
  .loc 1 27
  .loc 1 27
  .loc 1 27
  .loc 1 27
  .loc 1 27
  lea -32(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 27
  lea -24(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 27
  lea -16(%rbp), %rax
  mov (%rax), %rax
  push %rax
  .loc 1 27
  lea -8(%rbp), %rax
  mov (%rax), %rax
  push %rax
  pop %rdi
  pop %rsi
  pop %rdx
  pop %rcx
  mov $0, %rax
  call crypto_auth_hmacsha512256
  jmp .L.return.crypto_auth
.L.return.crypto_auth:
  mov %rbp, %rsp
  pop %rbp
  ret
  .globl crypto_auth_primitive
  .text
crypto_auth_primitive:
  push %rbp
  mov %rsp, %rbp
  sub $0, %rsp
  .loc 1 20
  .loc 1 20
  .loc 1 20
  .loc 1 20
  lea crypto_auth_PRIMITIVE(%rip), %rax
  movsxd (%rax), %rax
  movsxd %eax, %rax
  jmp .L.return.crypto_auth_primitive
.L.return.crypto_auth_primitive:
  mov %rbp, %rsp
  pop %rbp
  ret
  .globl crypto_auth_keybytes
  .text
crypto_auth_keybytes:
  push %rbp
  mov %rsp, %rbp
  sub $0, %rsp
  .loc 1 14
  .loc 1 14
  .loc 1 14
  .loc 1 14
  lea crypto_auth_KEYBYTES(%rip), %rax
  movsxd (%rax), %rax
  jmp .L.return.crypto_auth_keybytes
.L.return.crypto_auth_keybytes:
  mov %rbp, %rsp
  pop %rbp
  ret
  .globl crypto_auth_bytes
  .text
crypto_auth_bytes:
  push %rbp
  mov %rsp, %rbp
  sub $0, %rsp
  .loc 1 8
  .loc 1 8
  .loc 1 8
  .loc 1 8
  lea crypto_auth_BYTES(%rip), %rax
  movsxd (%rax), %rax
  jmp .L.return.crypto_auth_bytes
.L.return.crypto_auth_bytes:
  mov %rbp, %rsp
  pop %rbp
  ret
