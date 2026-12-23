; Splash and menu of the color cartridge. Everything up to the launch runs from work RAM, because it maps the picture banks.
; Pictures are loaded into the hidden half of video RAM (tiles in bank 0 or 1, map at $9800 or $9C00), so the screen never blanks.
DEF CUR   EQU $c000   ; selected game
DEF KEYS  EQU $c001
DEF BUF   EQU $c002   ; half to load next: 0 or 1
DEF TICK  EQU $c003
DEF SPLIT EQU $c004   ; the splash changes palettes 6 and 7 below line 71
DEF TOP   EQU $c010   ; the two palettes above it
DEF LOW2  EQU $c020   ; and below it
DEF LINE  EQU $c030   ; the blinking line's tiles
DEF WANT  EQU $c005   ; the marked answer:
DEF CONTINUE EQU 0
DEF NEWGAME  EQU 1
DEF ERASE    EQU 2
DEF KEEP     EQU 3    ; these two are the answers to whether to erase the save
DEF ERASED   EQU 4
; From build.py: PIX, the bank of the splash (the menu's four pictures follow), and ASK, that of the questions (for each game one
; picture for each marked answer).
SECTION "menu",ROMX[$4000],BANK[1]
ENTRY:
  ld a,d                          ; what the console left in A
  cp $11
  jp nz,NOCOLOR
  xor a
  ldh [$ffff],a
  ldh [$ff26],a
  ldh a,[$ff4d]
  add a
  jr c,.fast
  ld a,$30
  ldh [$ff00],a
  ld a,1
  ldh [$ff4d],a
  xor a
  ldh [$ff0f],a
  stop
.fast:
  ld hl,CODE
  ld de,main
  ld bc,CODE_END-main
.c: ld a,[hl+]
  ld [de],a
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.c
  jp main
LAUNCH:                           ; the state each game expects: clean video and work RAM, sound on
  call vblank
  xor a
  ldh [$ff40],a
  ldh [$ff47],a
  ld b,2
.b: ld a,b
  dec a
  ldh [$ff4f],a
  ld hl,$8000
.v: xor a
  ld [hl+],a
  ld a,h
  cp $a0
  jr nz,.v
  dec b
  jr nz,.b
  ld hl,$fe00
  ld b,$a0
  xor a
.o: ld [hl+],a
  dec b
  jr nz,.o
  ld a,$80
  ldh [$ff26],a
  ld a,$77
  ldh [$ff24],a
  ld a,$f3
  ldh [$ff25],a
  ld a,[CUR]
  ld e,a
  ld d,0
  ld hl,IMAGES
  add hl,de
  ld a,[hl]
  ld [$dfef],a
  ld hl,$c000
.w: xor a
  ld [hl+],a
  ld a,h
  cp $df
  jr nz,.w
  ld a,$91
  ldh [$ff40],a
  ld a,$fc
  ldh [$ff47],a
  ld a,[$dfef]
  jp GAMESTART
IMAGES: db IMG0,IMG1,IMG2,IMG3
NOCOLOR:                          ; a Game Boy without color: say so and stop
  ldh a,[$ff44]
  cp 145
  jr nz,NOCOLOR
  xor a
  ldh [$ff40],a
  ldh [$ff26],a
  ld hl,MSG
  ld de,$8000
.t: ld a,[hl+]
  ld b,a
  ld [de],a
  inc de
  ld a,b
  ld [de],a
  inc de
  ld a,h
  cp HIGH(MSG_MAP)
  jr nz,.t
  ld a,l
  cp LOW(MSG_MAP)
  jr nz,.t
  ld de,$9800
  ld b,18
.r: ld c,20
.c: ld a,[hl+]
  ld [de],a
  inc de
  dec c
  jr nz,.c
  ld a,e
  add 12
  ld e,a
  jr nc,.n
  inc d
.n: dec b
  jr nz,.r
  ld a,$e4
  ldh [$ff47],a
  ld a,$91
  ldh [$ff40],a
  xor a
  ldh [$ffff],a
.x: halt
  nop
  jr .x
CODE:
LOAD "wram",WRAM0[$c100]
main:
  xor a
  ld [CUR],a
  ld [KEYS],a
  ld [BUF],a
  ld [TICK],a
  ld [SPLIT],a
  ldh [$ff42],a
  ldh [$ff43],a
  call vblank
  ld a,$80                        ; white until the splash is ready
  ldh [$ff68],a
  ld b,64
  ld a,$ff
.p: ldh [$ff69],a
  dec b
  jr nz,.p
  xor a
  call show
  ld hl,$5700+48
  ld de,TOP
  ld b,32                         ; both pairs are next to each other in the bank and here
.q: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.q
  ld hl,$5000+15*32
  ld de,LINE
  ld b,20
.l: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.l
  ld a,1
  ld [SPLIT],a
wait:
  call frame
  and $09
  jr nz,menu
  ld hl,TICK
  inc [hl]
  ld a,[hl]
  cp 30
  jr z,.off
  cp 60
  jr nz,wait
  ld [hl],0
  call vblank
  ld de,LINE
  ld hl,$9800+15*32
  ld b,20
.on: ld a,[de]
  inc de
  ld [hl+],a
  dec b
  jr nz,.on
  jr wait
.off:
  call vblank
  ld hl,$9800+15*32
  ld b,20
  ld a,[LINE]                     ; its first cell is empty
.of: ld [hl+],a
  dec b
  jr nz,.of
  jr wait
menu:
  ld a,[CUR]
  inc a
  call show
.loop:
  call frame
  ld b,a
  and $09
  jr nz,.go
  bit 6,b
  jr nz,.up
  bit 7,b
  jr nz,.down
  bit 2,b                         ; Select also moves on
  jr z,.loop
.down:
  ld a,[CUR]
  inc a
  jr .st
.up:
  ld a,[CUR]
  dec a
.st: and 3
  ld [CUR],a
  jr menu
.go: call saved
  jr nz,.start
  ld [WANT],a
.ask: ld a,[CUR]                    ; five pictures for each game
  ld b,a
  add a
  add a
  add b
  ld b,a
  ld a,[WANT]
  add b
  add ASK-PIX
  call show
.key: call frame
  ld b,a
  and $09
  jr nz,.picked
  bit 1,b
  jr nz,.back
  ld hl,ABOVE
  bit 6,b
  jr nz,.move
  ld hl,BELOW
  ld a,b
  and $84
  jr z,.key
.move:
  ld a,[WANT]
  ld e,a
  ld d,0
  add hl,de
  ld a,[hl]
.set: ld [WANT],a
  jr .ask
.back:
  ld a,[WANT]
  cp KEEP
  jr c,menu
.unsure: ld a,ERASE
  jr .set
.picked:
  ld a,[WANT]
  cp KEEP
  jr z,.unsure
  cp ERASE
  ld a,KEEP
  jr z,.set
  call saved
  ld a,[WANT]
  and a
  jr z,.resume
  cp ERASED
  jr nz,.start
  ld l,0                          ; without its mark it is not a save
  ld [hl],l
  jp menu
.resume: dec l                    ; the byte the games look at
  ld [hl],$5a
.start: ld a,4
  ld [$2000],a
  jp LAUNCH
; Z and A = 0 if the selected game has a good save (see engine/save.asm). Also tells the game not to use it; hl = the byte after that one.
saved:
  ld a,$0a
  ld [$0000],a
  ld a,[CUR]
  add LOW(SLOTS)
  ld l,a
  ld h,HIGH(SLOTS)
  ld h,[hl]
  ld a,[CUR]
  and a
  ld a,2                          ; DuckTales keeps its save in another RAM bank
  jr z,.b
  inc a
.b: ld [$4000],a
  ld l,254
  ld [hl],0
  ld l,4
  ld c,250
  ld de,$1d5a
.s: ld a,[hl+]
  add e
  ld e,a
  xor d
  rlca
  ld d,a
  dec c
  jr nz,.s
  ld l,c
  ld a,[hl+]
  cp "D"
  ret nz
  ld a,[hl+]
  cp "A"
  ret nz
  ld a,[hl+]
  cp e
  ret nz
  ld a,[hl]
  cp d
  ret nz
  ld l,255
  xor a
  ret
ABOVE: db ERASE,CONTINUE,NEWGAME,ERASED,KEEP      ; the answer above each one, and the one below it
BELOW: db NEWGAME,ERASE,CONTINUE,ERASED,KEEP
SLOTS: db $bd,$bd,$bf,$be
  assert LOW(SLOTS) < 252
frame:                            ; one frame, then A = keys newly pressed
  call vblank
  ld a,$20
  ldh [$ff00],a
  ldh a,[$ff00]
  ldh a,[$ff00]
  ldh a,[$ff00]
  ldh a,[$ff00]
  cpl
  and $0f
  swap a
  ld b,a
  ld a,$10
  ldh [$ff00],a
  REPT 8
  ldh a,[$ff00]
  ENDR
  cpl
  and $0f
  or b
  ld b,a
  ld a,$30
  ldh [$ff00],a
  ld a,[KEYS]
  cpl
  and b
  ld c,a
  ld a,b
  ld [KEYS],a
  ld a,c
  ret
vblank:                           ; wait for the next one; on the splash, change two palettes on the way
  ld a,[SPLIT]
  and a
  jr z,.end
.a: ldh a,[$ff44]
  cp 70
  jr nz,.a
  ld a,$b0
  ldh [$ff68],a
  ld hl,LOW2
  ld c,$69
.b: ldh a,[$ff44]
  cp 71
  jr nz,.b
.m: ldh a,[$ff41]                 ; the drawing part of line 71, then its end
  and 3
  cp 3
  jr nz,.m
.h: ldh a,[$ff41]
  and 3
  jr nz,.h
  REPT 16
  ld a,[hl+]
  ldh [c],a
  ENDR
.end: ldh a,[$ff44]
  cp 144
  jr z,.end
.w: ldh a,[$ff44]
  cp 144
  jr nz,.w
  ld a,[SPLIT]
  and a
  ret z
  ld a,$b0
  ldh [$ff68],a
  ld hl,TOP
  ld b,16
.t: ld a,[hl+]
  ldh [$ff69],a
  dec b
  jr nz,.t
  ret
; A = picture. Loads it in five frames and shows it in the sixth.
show:
  add PIX
  ld [$2000],a
  ld a,[BUF]
  ldh [$ff4f],a
  ld de,$4000                     ; tiles: 256 in three frames
  ld h,$80
  ld b,96
  call dma
  ld de,$4600
  ld h,$86
  ld b,96
  call dma
  ld de,$4c00
  ld h,$8c
  ld b,64
  call dma
  ld a,[BUF]                      ; the map, then its attributes
  add a
  add a
  add $98
  ld h,a
  push hl
  xor a
  ldh [$ff4f],a
  ld de,$5000
  ld b,36
  call dma
  pop hl
  ld a,1
  ldh [$ff4f],a
  ld de,$5240
  ld a,[BUF]
  and a
  jr z,.a
  ld de,$5480
.a: ld b,36
  call dma
  xor a
  ldh [$ff4f],a
  call vblank
  xor a
  ld [SPLIT],a
  ld a,$80
  ldh [$ff68],a
  ld hl,$5700
  ld b,64
.p: ld a,[hl+]
  ldh [$ff69],a
  dec b
  jr nz,.p
  ld a,[BUF]
  ld b,a
  xor 1
  ld [BUF],a
  ld a,b
  swap a
  rrca
  or $91
  ldh [$ff40],a
  ret
dma:                              ; DE to H00 in video RAM, B blocks of 16 bytes, in the next vertical blank
  push hl
  push bc
  call vblank
  pop bc
  pop hl
  ld a,d
  ldh [$ff51],a
  ld a,e
  ldh [$ff52],a
  ld a,h
  ldh [$ff53],a
  xor a
  ldh [$ff54],a
  ld a,b
  dec a
  ldh [$ff55],a
  ret
CODE_END:
ENDL
