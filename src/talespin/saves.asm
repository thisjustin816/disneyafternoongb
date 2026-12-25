; Saves when a level is done.
DEF SLOT EQU $bf00
; the game's title is about to start: b = 1 if a save is back instead
game_starts:
  call save_get
  ld b,0
  ret nc
  inc b
  ret
; the next level is about to start
level_done:
  ld hl,$cd67
  inc [hl]
  jp save_put
PARTS:
  dw $cd65
  db $4b
  dw $ceec
  db 4
  dw 0
INCLUDE "save.asm"
