; Color for the games that share DuckTales 2's engine: runs from cartridge RAM bank 3.
; Work RAM stubs (hooks.py) map this bank, call an entry and map the old one back. colors.py says what the tables hold. The names in
; capitals that nothing here defines come from each game's build settings (build.py).
DEF SH EQU $FFF9                  ; the RAM bank that is mapped, minus one
DEF ROMB EQU $FF98                ; the game's own copy of its ROM bank number
DEF BGT EQU $B000                 ; palette of each background tile number
SECTION "ram",ROM0[$0000]
LOAD "ramcode",SRAM[$A000]
  jp set_loaded                   ; $a000
  jp part_loaded                  ; $a003
  jp screen_on                    ; $a006
  jp flush                        ; $a009
  ldh a,[LIST_END]                ; $a00c
  jr thin
  jp mode_starts                  ; $a010
  ds $14-@+$A000,0
  jp VBL
  jp STATI
  reti
  ds 2,0
  jp full                         ; $a01d
scene: db 0                       ; whose colors to show
shown: db $ff                     ; whose colors are in the palettes, and at which brightness
shownl: db $ff
oldbank: db 0
; The LCD draws ten sprites on a line, the first ones in the list. Where a second sprite makes them more than ten, take it away,
; or it would cost another character a piece. A = end of the list at $C000.
thin:
  cp 11*4
  ret c
  ld d,a
  ld hl,$c003
.o: ld a,[hl]
  and $18                         ; a second sprite uses video bank 1, and so does a shaded copy, which keeps bit 4
  cp $08
  jr nz,.next
  push hl
  ld a,l
  sub 3
  ld l,a
  ld e,[hl]
  ld bc,0                         ; sprites on its first line and on its last
  ld l,c
.c: ld a,[hl]
  sub e
  jr c,.above
  cp 8
  jr nc,.n
  inc c
  and a
  jr nz,.n
  inc b
  jr .n
.above: cp $f9
  jr c,.n
  inc b
.n: ld a,l
  add 4
  ld l,a
  cp d
  jr c,.c
  pop hl
  ld a,b
  cp 11
  jr nc,.away
  ld a,c
  cp 11
  jr c,.next
.away: ld a,l
  sub 3
  ld l,a
  ld [hl],0
  add 3
  ld l,a
.next: ld a,l
  add 4
  ld l,a
  cp d
  jr c,.o
  ret
; The list holds 40 sprites and is full: take all second sprites away and close the gaps, or characters that come later would lose
; pieces. Returns hl = the new end.
full:
  ld hl,$c000
  ld d,h
  ld e,l
.n: inc l
  inc l
  inc l
  ld a,[hl]
  and $18
  cp $08                        ; a second sprite, as above
  jr z,.next
  dec l
  dec l
  dec l
  REPT 3
    ld a,[hl+]
    ld [de],a
    inc e
  ENDR
  ld a,[hl]
  ld [de],a
  inc e
.next: inc l
  ld a,l
  cp $a0
  jr c,.n
  ld l,e
  ret
; map the bank with the tables; the interrupt handler maps back what the shadow says
tables_in:
  ldh a,[ROMB]
  ld [oldbank],a
  ld a,BANK_T
  ldh [ROMB],a
  ld [$2000],a
  ret
tables_out:
  ld a,[oldbank]
  ldh [ROMB],a
  ld [$2000],a
  ret
; hl = the 64 palette numbers of set a, or carry if the set has none
row:
  ld l,a
  ld h,HIGH(T_IDX)
  ld a,[hl]
  cp $ff
  scf
  ret z
  ld h,0
  ld l,a
  add hl,hl
  add hl,hl
  add hl,hl
  add hl,hl
  add hl,hl
  add hl,hl
  ld a,h
  add HIGH(T_ROWS)
  ld h,a
  and a
  ret
; redrawn tiles of the set that is in the game's buffer ($c100)
fix:
  ldh a,[CURSET]
  ld l,a
  ld h,HIGH(T_IDX)
  inc h
  ld a,[hl]
  and a
  ret z
  dec a
  add a
  ld l,a
  ld h,HIGH(T_FIXES)
  ld a,[hl+]
  ld h,[hl]
  ld l,a
.n: ld a,[hl+]
  cp $ff
  ret z
  ld e,a
  swap a
  ld d,a
  and $f0
  ld e,a
  ld a,d
  and $0f
  add $c1
  ld d,a
  ld b,16
.c: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.c
  jr .n
; de = where the palette numbers of slot c go
place:
  ld a,c
  cp 4
  jr nc,.bg4
  cp 2
  jr nc,.both
  rrca
  rrca
  ld e,a
  ld d,HIGH(OBT)
  ret
.both: rrca                       ; slots 2 and 3 can hold sprites or background
  rrca
  ld e,a
  ld d,HIGH(BGT)
  ret
.bg4: sub 4
  rrca
  rrca
  ld e,a
  ld d,HIGH(BGT)
  ret
; a background set is in the buffer: show its scene, if it has one
choose_scene:
  ldh a,[CURSET]
  ld l,a
  ld h,HIGH(T_IDX)+2
  ld a,[hl]
  cp $ff
  ret z
  IF DEF(MODE_IN_LEVEL)
  bit 7,a                         ; this set only counts outside the levels
  jr z,.set
  ld l,a
  ld a,[MODE]
  cp MODE_IN_LEVEL
  ret z
  ld a,l
  and $7f
  ENDC
.set: ld [scene],a
  ret
; a whole set is in the buffer, c = its slot
set_loaded:
  push bc
  call tables_in
  push bc
  call fix
  pop bc
  ld a,c
  cp 4
  call nc,choose_scene
  ldh a,[CURSET]
  call row
  jr c,.end
  call place
  ld b,64
  call copy
  ld a,c
  sub 2
  cp 2
  jr nc,.end                      ; sprites can use slots 2 and 3 too
  ld bc,-64
  add hl,bc
  ld d,HIGH(OBT)
  ld a,e
  sub 64
  ld e,a
  ld b,64
  call copy
.end: call tables_out
  pop bc
  ret
copy: ld a,[hl+]
  ld [de],a
  inc e
  dec b
  jr nz,copy
  ret
; part of a set: PCNT tiles from tile PSRC go to tile PDST of slot c
part_loaded:
  ld a,c
  cp 4
  jr c,.go
  ld a,[PCNT]                    ; one background tile at a time is animation: same colors
  dec a
  ret z
.go: push bc
  call tables_in
  push bc
  call fix
  pop bc
  IF DEF(PARTS_CHOOSE_SCENE)
  ld a,c
  cp 4
  call nc,choose_scene
  ENDC
  ldh a,[CURSET]
  call row
  jr c,.end
  ld a,[PSRC]
  add l
  ld l,a
  jr nc,.h
  inc h
.h: call place
  ld a,[PDST]
  add e
  ld e,a
  ld a,[PCNT]
  ld b,a
  ld a,c
  cp 4
  jr nc,.one
  cp 2
  jr c,.one
  push hl
  push de
  push bc
  ld d,HIGH(OBT)
  call copy
  pop bc
  pop de
  pop hl
.one: call copy
.end: call tables_out
  pop bc
  ret
; the screen is about to come on: colors of everything in both maps, and the palettes
screen_on:
  ldh a,[$ff40]
  add a
  ret c
  push bc
  push de
  push hl
  IF DEF(PORTRAIT_MODE)
  ld a,[MODE]
  cp PORTRAIT_MODE
  call z,portraits
  ENDC
  ld hl,$9800
  ld d,HIGH(BGT)
  ld c,$4f
.r: xor a
  ldh [c],a
  ld a,[hl]
  ld e,a
  ld a,1
  ldh [c],a
  ld a,[de]
  ld [hl+],a
  ld a,h
  cp $a0
  jr nz,.r
  xor a
  ldh [c],a
  call tables_in
  call shades
  call palettes
  call tables_out
  pop hl
  pop de
  pop bc
  ret
  IF DEF(PORTRAIT_MODE)
; what is behind the portraits has its tiles in video bank 1, and a palette for each portrait
portraits:
  ld hl,BGT+PORTRAIT_TILES
  ld a,PORTRAIT_ATTRIBUTE
.p: ld b,9
.c: ld [hl+],a
  dec b
  jr nz,.c
  inc a
  cp PORTRAIT_ATTRIBUTE+2
  jr nz,.p
  ret
  ENDC
; b = the shades the game asked for. With the background switched off, a Game Boy shows shade 0 everywhere.
shades:
  ldh a,[$ff47]
  ld b,a
  ldh a,[$ff40]
  rrca
  ret c
  ld a,b
  and 3
  ld b,a
  add a
  add a
  or b
  ld b,a
  swap a
  or b
  ld b,a
  ret
INCLUDE "palettes.asm"
; in VBlank: the queue of screen changes with their colors, then the palettes if there is time left for them
flush:
  call queue
  ldh a,[$ff44]
  cp 149
  ret nc
  cp 144
  ret c
  call shades
  jp palettes
queue:
  ld a,[$c500]
  and a
  ret nz
  ld hl,$c502
  ld a,[hl]
  and a
  jr z,.empty
.e: ld d,a
  inc hl
  ld a,[hl+]
  ld e,a
  ld a,[hl+]
  ld b,a
.t: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.t
  ld a,[hl]
  and a
  jr nz,.e
  ld hl,$c502
  ld a,1
  ldh [$ff4f],a
  ld a,[hl+]
.a: ld d,a
  ld a,[hl+]
  ld e,a
  ld a,[hl+]
  ld b,a
  ld a,d
  cp $98
  jr c,.skip
  ld a,b
.c: ld b,HIGH(BGT)
  push af
  ld a,[hl+]
  ld c,a
  ld a,[bc]
  ld [de],a
  inc de
  pop af
  dec a
  jr nz,.c
.next: ld a,[hl+]
  and a
  jr nz,.a
  xor a
  ldh [$ff4f],a
  jr .empty2
.skip: ld c,b
  ld b,0
  add hl,bc
  jr .next
.empty2:
  xor a
.empty: ld [$c501],a
  ld [$c502],a
  inc a
  ld [$c500],a
  ret
INCLUDE "saves.asm"
CODE_END:
ENDL
SECTION "boot",ROMX[BOOT],BANK[1]
; called by the loader with interrupts off: double speed, clean colors, and the code above into RAM bank 3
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
.z: xor a
  ld [de],a
  inc de
  ld a,d
  cp $bd                          ; the saves start here
  jr nz,.z
  xor a
  ld h,HIGH(OBT)
  ld l,a
.o: ld [hl+],a
  inc e
  jr nz,.o
  ld [$4000],a
  inc a                           ; the tiles in video bank 1 never change
  ldh [$ff4f],a
  ld hl,T_OV
.v: ld a,[hl+]
  and a
  jr z,.x
  ld d,a
  ld a,[hl+]
  ld e,a
  ld b,8
.w: xor a
  ld [de],a
  inc de
  ld a,[hl+]                      ; they only use the third color
  ld [de],a
  inc de
  dec b
  jr nz,.w
  jr .v
.x:
  ld hl,T_COPIES
.y: ld a,[hl+]
  and a
  jr z,.z2
  ld d,a
  ld a,[hl+]
  ld e,a
  ld b,16
.u: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.u
  jr .y
.z2:
  IF DEF(PORTRAIT_MODE)
  ld hl,T_BEHIND
  ld de,$9000+16*PORTRAIT_TILES
  ld bc,16*18
.f: ld a,[hl+]
  ld [de],a
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.f
  ENDC
  ldh [$ff4f],a
  ret
