; Color for TaleSpin: runs from cartridge RAM bank 3. Work RAM stubs (relocation.py) map this bank, call an entry and map the old one
; back. colors.py says what the tables hold.
DEF SHOWS EQU $c0b8                ; the game's ROM bank, counted from its own first bank
SECTION "ram",ROM0[$0000]
LOAD "ramcode",SRAM[$A000]
  jp set_loaded                   ; $a000
  jp screen_on                    ; $a003
  jp flush                        ; $a006
  jp game_starts                  ; $a009
  jp level_done                   ; $a00c
  jp set_streamed                 ; $a00f
  ds $14-@+$A000,0
  jp VBL
  jp STATI
  jp TIMER
scene: db TEXT                    ; whose colors to show
place: db TEXT                    ; the scene of the last background set
fresh: db 0                       ; a background set came in since the screen was last switched on
shown: db $ff                     ; what the palettes hold: scene, BGP, OBP0, OBP1
shownb: ds 3,$ff
oldbank: db 0
step: db 0
; map the bank with the tables; the interrupt handler maps back what the shadow says
tables_in:
  ld a,[SHOWS]
  ld [oldbank],a
  ld a,BANK_T-ROM_BANK
  ld [SHOWS],a
  ld a,BANK_T
  ld [$2100],a
  ret
tables_out:
  ld a,[oldbank]
  ld [SHOWS],a
  add ROM_BANK
  ld [$2100],a
  ret
; a set was unpacked. hl = where it starts plus 2, de = where it went, bc = its size in bytes
set_loaded:
  push de
  push bc
  ld b,h
  ld c,l
  call tables_in
  ld hl,T_SETS
.f: ld a,[hl+]
  and a
  jr z,.none
  cp b
  jr nz,.n
  ld a,[hl]
  cp c
  jr z,.found
.n: ld a,l
  add 6
  ld l,a
  jr nc,.f
  inc h
  jr .f
.none: pop bc
  pop de
  jp tables_out
.found: inc hl
  pop bc
  REPT 4                          ; bc = number of tiles
  srl b
  rr c
  ENDR
  ld a,c                          ; 128 at most
  cp 128
  jr c,.c
  ld c,128
.c: ld a,b
  and a
  jr z,.c2
  ld c,128
.c2: pop de
  push de
  ld a,d
  cp $88
  jr nc,.notobj
  xor e                           ; e = the first tile, d in $80-$87 and the low half of e is 0
  and $0f
  xor e
  swap a
  ld e,a
  call obrow
  inc hl
  jr .rows
.notobj: cp $90
  jr nc,.bg
  ld e,128
  call obrow
  ld e,128
  call bgrow
  jr .rows
.bg: ld e,0
  ld c,128                        ; the redraws can use a tile past the set's end
  inc hl
  call bgrow
.rows: ld a,[hl+]                 ; the set's scene: $ff none, $fe text, $fd back to the level's
  push hl
  call choose
  pop hl
  ld a,[hl+]                      ; redrawn tiles
  ld h,[hl]
  ld l,a
  or h
  pop bc                          ; bc = where the set went
  jr z,.end
.t: ld a,[hl+]
  cp $ff
  jr z,.end
  swap a
  ld e,a
  and $0f
  add b
  ld d,a
  ld a,e
  and $f0
  ld e,a
  push bc
  ld b,16
.w: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.w
  pop bc
  jr .t
.end: jp tables_out
; a level's next set starts to come in with the screen on, so VBlank can use oldbank in the middle of this
set_streamed:
  ld a,d
  cp $90
  jr nc,.b
  set 7,h                         ; how the table tells sprites that are streamed
.b:
  ld a,[SHOWS]
  push af
  call set_loaded
  xor a                           ; the screen does not come on again for it
  ld [fresh],a
  pop af
  ld [SHOWS],a
  add ROM_BANK
  ld [$2100],a
  ret
; hl = number of a row of palette numbers, e = first tile, c = how many. Keeps bc, moves hl on.
obrow: ld d,HIGH(OBT)
  jr rowc
bgrow: ld d,HIGH(BGT)
rowc: ld a,[hl+]
  cp $ff
  ret z
  push hl
  push bc
  srl a
  ld h,a
  ld a,0
  rra
  ld l,a
  ld a,h
  add HIGH(T_ROWS)
  ld h,a
.c: ld a,[hl+]
  ld [de],a
  inc e
  dec c
  jr nz,.c
  pop bc
  pop hl
  ret
choose:
  cp $ff
  ret z
  cp $fe
  jr z,.text
  cp $fd
  jr z,.back
  cp ICE                          ; the bonus stage and the ending show the ice cave's tiles as clouds
  jr nz,.set
  ld a,[$cd67]
  cp 3                            ; the ice cave's own level
  ld a,ICE
  jr z,.set
  inc a
.set: ld [scene],a
  ld [place],a
  ld a,1
  ld [fresh],a
  ret
.back: ld a,[place]
  ld [scene],a
  ret
.text: ld a,[fresh]               ; the font alone: a page of text. With a picture it belongs to the picture.
  and a
  ret nz
  ld a,TEXT
  ld [scene],a
  ret
; the screen is about to come on: colors of everything in both maps, and the palettes
screen_on:
  xor a
  ld [fresh],a
  ld hl,$9800
  ld d,HIGH(BGT)
  ld c,$4f
.r: xor a
  ldh [c],a
  ld e,[hl]
  inc a
  ldh [c],a
  ld a,[de]
  ld [hl+],a
  bit 5,h
  jr z,.r
  xor a
  ldh [c],a
  ld hl,$c0a4
  jr palettes
; at the start of VBlank, before the game's handler writes the registers
flush:
  ldh a,[$ff44]
  cp 146
  ret nc
  cp 144
  ret c
  ld hl,$c0a4
  ld a,[$c0bb]
  dec a
  jr z,palettes
  ld l,$ae
; hl = the registers that are about to be shown: write the palettes if anything changed
palettes:
  ld a,[hl+]
  inc hl
  inc hl
  ld b,[hl]
  rrca
  jr c,.on
  ld a,b                          ; background switched off: a Game Boy shows shade 0 everywhere
  and 3
  ld b,a
  add a
  add a
  or b
  ld b,a
  swap a
  or b
  ld b,a
.on: inc hl
  ld a,[hl+]
  ld d,a
  ld e,[hl]
  ld a,[scene]
  ld c,a
  ld hl,shown
  ld a,[hl+]
  cp c
  jr nz,.new
  ld a,[hl+]
  cp b
  jr nz,.new
  ld a,[hl+]
  cp d
  jr nz,.new
  ld a,[hl]
  cp e
  ret z
.new: ld hl,shownb+2
  ld a,e
  ld [hl-],a
  ld a,d
  ld [hl-],a
  ld a,b
  ld [hl-],a
  ld [hl],c
  xor a                           ; the game fades with $90 and $40. In color each color goes lighter by itself.
  ld [step],a
  ld a,b
  cp d
  jr nz,.plain
  cp e
  jr nz,.plain
  ld c,FADE
  cp $90
  jr z,.fade
  ld c,FADE*2
  cp $40
  jr nz,.plain
.fade: ld a,c
  ld [step],a
  ld b,$e4
  ld d,b
  ld e,b
.plain: push de
  call tables_in
  ld a,[scene]                    ; 128 bytes a scene
  srl a
  ld d,a
  ld a,0
  rra
  ld e,a
  ld a,d
  add HIGH(T_PAL)
  ld h,a
  ld a,[step]
  add h
  ld h,a
  ld c,$68
  ld a,$80
  ldh [c],a
  inc c
  ld d,8
  call some
  pop bc                          ; b = OBP0, c = OBP1
  push bc
  ld c,$6a
  ld a,$80
  ldh [c],a
  inc c
  ld d,7
  call some
  pop bc
  ld b,c
  ld c,$6b
  ld d,1
  call some
  jp tables_out
; d palettes from h:e to register c, their four colors picked by the shades in b
some:
  push hl
FOR V,4
  ld a,b
  IF V == 0
  add a
  ELIF V == 1
  rrca
  ELIF V == 2
  rrca
  rrca
  rrca
  ELSE
  swap a
  rrca
  ENDC
  and 6
  ld [.v0+(.v1-.v0)*V+2],a
ENDR
  pop hl
  ld a,b
  and a
  jr z,.white
.b:
.v0: ld a,e
  or 0
  ld l,a
  ld a,[hl+]
  ldh [c],a
  ld a,[hl]
  ldh [c],a
.v1:
  REPT 3
  ld a,e
  or 0
  ld l,a
  ld a,[hl+]
  ldh [c],a
  ld a,[hl]
  ldh [c],a
  ENDR
  ld a,e
  add 8
  ld e,a
  dec d
  jr nz,.b
  ret
.white: ld a,d
  add a
  add a
  add a
  ld d,a
  add e
  ld e,a
  ld a,$ff
.w: ldh [c],a
  dec d
  jr nz,.w
  ret
INCLUDE "saves.asm"
CODE_END:
ENDL
SECTION "boot",ROMX[BOOT],BANK[1]
; called by the loader with interrupts off: double speed comes first (start.asm), then the code above into RAM bank 3
boot:
  ld a,3
  ld [$4000],a
  ld hl,$4000
  ld de,$a000
.c: ld a,[hl+]
  ld [de],a
  inc de
  ld a,d
  cp $a4
  jr nz,.c
  ld h,HIGH(OBT)
  xor a
  ld l,a
.o: ld [hl+],a
  inc e
  jr nz,.o
.p: ld [hl+],a
  inc e
  jr nz,.p
  ld [$4000],a
  ret
