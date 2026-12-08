bits 32
org CODE_RVA
    dd worker, count_read, state
worker:
    pushfd
    pushad
    call .base
.base:
    pop ebp
    sub ebp, .base
    lea eax, [ebp+0x1740]
    cmp [esp+40], eax
    jne .resume
    mov edi, 2
    call policy
    test eax, eax
    jnz .defer
.resume:
    popad
    popfd
    push ebp
    mov ebp, esp
    push ecx
    push ecx
    jmp 0x6ff1
.defer:
    popad
    popfd
    xor eax, eax
    ret 4
count_read:
    pushfd
    pushad
    call .base
.base:
    pop ebp
    sub ebp, .base
    lea eax, [ebp+0x585b]
    cmp [esp+36], eax
    jne .resume
    mov edi, 8
    call policy
.resume:
    popad
    popfd
    push ebp
    mov ebp, esp
    push esi
    push edi
    jmp 0x1103

; Exact known SBEMUL image; tested 11025/22050 Hz 8-bit streams.
; The original Doom profile retains its specific block-boundary guard.
; Return 1 to defer a worker, 0 to run its original body.
; All callers save flags/registers. No waiting, allocation or PCM writes.
policy:
    lea ebx, [ebp+0x1740]
    cmp dword [ebx+4], 0
    je .clear
    cmp word [ebp+0x182e], 8
    jne .clear
    cmp word [ebp+0x1822], 1
    jb .clear
    cmp word [ebp+0x1822], 2
    ja .clear
    mov eax, [ebp+0x1824]
    cmp eax, 11025
    je .rate_ok
    cmp eax, 22050
    jne .clear
.rate_ok:
    movzx ecx, word [ebp+0x1822]
    imul eax, ecx
    cmp eax, [ebp+0x1828]
    jne .clear
    mov eax, [ebx+20]
    cmp eax, 16
    jb .clear
    cmp eax, 132
    ja .clear
    mov ecx, [ebx+52]
    mov edx, [ebx+48]
    test ecx, ecx
    jz .clear
    test edx, edx
    jz .clear
    shl eax, 2
    cmp [ecx+4], eax
    jb .clear
    cmp dword [ecx+4], 65536
    ja .clear
    mov esi, [edx]
    sub esi, [ecx]
    cmp esi, [ecx+4]
    jae .clear
    mov ebx, [ecx]
    lea eax, [ebp+frequency]
    push eax
    call [ebp+QPC_IAT]
    push edx
    push eax
    cmp dword [ebp+frequency+4], 0
    jne .bad_frequency
    mov eax, [ebp+frequency]
    xor edx, edx
    mov ecx, 20
    div ecx
    mov ecx, eax
    pop eax
    pop edx
    test ecx, ecx
    jz .clear
    cmp edi, 8
    je .observe
    cmp dword [ebp+valid], 1
    jne .allow
    cmp [ebp+reload], ebx
    jne .clear
    mov ebx, [ebp+0x1774]
    mov ebx, [ebx+4]
    cmp ebx, [ebp+ring_size]
    jne .clear
    sub eax, [ebp+tick]
    sbb edx, [ebp+tick_high]
    test edx, edx
    jnz .clear
    cmp eax, ecx
    jae .clear
; Retain the proven Doom profile exactly.
    cmp dword [ebp+0x1824], 11025
    jne .generic
    cmp word [ebp+0x1822], 2
    jne .generic
    cmp dword [ebp+0x1754], 128
    jne .generic
    cmp ebx, 4096
    jne .generic
    lea eax, [esi+128]
    shr eax, 8
    mov edx, [ebp+position]
    shr edx, 8
    sub eax, edx
    and eax, 15
    cmp eax, 1
    jbe .allow
    jmp .defer
.generic:
    mov eax, [ebp+0x1828]
    imul eax, 18
    xor edx, edx
    mov ecx, 1000
    div ecx
    xor edx, edx
    div dword [ebp+0x1754]
    imul eax, [ebp+0x1754]
    cmp eax, [ebp+0x1754]
    jae .budget_ready
    mov eax, [ebp+0x1754]
.budget_ready:
    mov ecx, eax
    mov eax, esi
    add eax, ebx
    sub eax, [ebp+position]
    xor edx, edx
    div ebx
    add edx, [ebp+0x1754]
    cmp edx, ecx
    jbe .allow
.defer:
    mov eax, 1
    ret
.observe:
    mov [ebp+tick], eax
    mov [ebp+tick_high], edx
    mov [ebp+position], esi
    mov [ebp+reload], ebx
    mov ecx, [ebp+0x1774]
    mov ecx, [ecx+4]
    mov [ebp+ring_size], ecx
    mov dword [ebp+valid], 1
.allow:
    xor eax, eax
    ret
.bad_frequency:
    pop eax
    pop edx
.clear:
    mov dword [ebp+valid], 0
    jmp .allow
    align 4
state:
valid:
    dd 0
position:
    dd 0
reload:
    dd 0
tick:
    dd 0
tick_high:
    dd 0
ring_size:
    dd 0
frequency:
    dq 0
