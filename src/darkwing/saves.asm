; Saves on the way to the next land, once a land is done. A new screen mode is about to start; its number is in $C0A0.
DEF SLOT EQU $be00
mode_starts:
  call save_get
  ret c
  ld a,[$c0a0]
  cp 2                            ; the map
  ret nz
  ld a,[$c909]                    ; the lands that are done
  and a
  jp nz,save_put
  ret
PARTS:
  dw $c0a0
  db 1
  dw $c0a9
  db 1
  dw $c900
  db $7c
  dw 0
INCLUDE "save.asm"
