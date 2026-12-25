; Saves when a land is done.
DEF SLOT EQU $bd00
; a new part of the game is about to start (its number in $C625)
state_starts:
  call save_get
  jr c,.end
  ld a,[$c625]
  dec a                           ; choosing a land
  jr nz,.end
  ld a,[$c627]
  and $80                         ; back from one: the result comes next
  ld hl,$c62a                     ; the lands that are done
  ld b,5
.l: or [hl]
  inc l
  dec b
  jr nz,.l
  and a
  call nz,save_put
.end: ld a,[$c625]
  ret
PARTS:
  dw $c625
  db 12
  dw $ca10
  db 16
  dw 0
INCLUDE "save.asm"
