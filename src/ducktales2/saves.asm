; Saves on the way to the next land, once a land is done. A new screen mode is about to start; its number is in $C0A0.
DEF SLOT EQU $bd00
mode_starts:
  call save_get
  ret c
  ld a,[$c0a0]
  cp 2                            ; the map
  jr z,.go
  cp 4                            ; the shop
  jr z,.go
  cp 8                            ; the island
  ret nz
.go:
  ld a,[$c920]                    ; the lands that are done
  and a
  jp nz,save_put
  ret
PARTS:
  dw $c0a0
  db 1
  dw $c900
  db $b7
  dw 0
INCLUDE "save.asm"
