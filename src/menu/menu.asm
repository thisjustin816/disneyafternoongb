; Title screen and menu of the color cartridge. A cartridge with one game has only the questions about its save. Everything up to the
; launch runs from work RAM, because it maps the picture banks and the banks of the games' sound code. The menu's pictures are loaded
; into the hidden half of video RAM (tiles in bank 0 or 1, map at $9800 or $9C00), so the screen doesn't blank between them.
;
; The sound code of the games has its memory in $C000-$CFFF or in $DE00-$DFFF, so everything here is between the two.
DEF CUR   EQU $d000   ; selected game
DEF KEYS  EQU $d001
DEF BUF   EQU $d002   ; half to load next: 0 or 1
DEF TICK  EQU $d003
DEF BANKED EQU $d004  ; the ROM bank that the music goes back to
DEF PLAYS EQU $d006   ; the game whose music plays
DEF RETURN EQU $d008  ; the stack while title_frame reads colors with it
DEF STACK EQU $de00
DEF WANT  EQU $d005   ; the marked answer:
DEF CONTINUE EQU 0
DEF NEWGAME  EQU 1
DEF ERASE    EQU 2
DEF KEEP     EQU 3    ; these two are the answers to whether to erase the save
DEF ERASED   EQU 4
; From build.py: PIX, the bank of the title screen (the menu's pictures follow), and ASK, that of the questions (for each game one picture
; for each marked answer); GAMES, how many there are; and for each game, its image's bank in IMAGE_LIST, a row of SAVE_LIST and one of
; DRIVER_LIST. From pictures.py: MOVING, the first line whose colors stay, and the parts of the title screen's bank.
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
LAUNCH:                           ; the state each game expects: clean memory, and sound as the console starts with
  call sync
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
  ldh [$ff26],a
  ld c,$30
.wave:
  ldh [c],a
  cpl
  inc c
  bit 6,c
  jr z,.wave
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
  ld e,[hl]
  call clear_high                 ; before work RAM, where the stack is
  ld hl,$c000
.w: xor a
  ld [hl+],a
  ld a,h
  cp $e0
  jr nz,.w
  ld a,$91
  ldh [$ff40],a
  ld a,$fc
  ldh [$ff47],a
  ld a,e
  jp GAMESTART
clear_high:
  ld c,$80
  xor a
.h: ldh [c],a
  inc c
  bit 7,c
  jr nz,.h
  ret
IMAGES: db IMAGE_LIST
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
LOAD "wram",WRAMX[$d010],BANK[1]
main:
  ld sp,STACK
  xor a
  ld [CUR],a
  ld [KEYS],a
  ld [BUF],a
  ld [TICK],a
  ldh [$ff42],a
  ldh [$ff43],a
  dec a
  ld [PLAYS],a                    ; none
IF GAMES == 1                     ; start the game, or ask about its save
  call saved
  jr nz,menu.start
  call sync
  call white
  xor a
  call play
  jp menu.go
ELSE
  call sync
  call white
  ld a,PIX
  call map_bank
  xor a
  call play
  ld d,HIGH(TITLE_TILES)          ; the title screen fills both halves of video RAM
  xor a
  call tiles
  ld d,HIGH(TITLE_TILES)+$10
  ld a,1
  call tiles
  xor a                           ; one map with the prompt, one without it
  ld h,$98
  ld de,TITLE_MAP
  call map
  ld a,1
  ld h,$98
  ld de,TITLE_ATTRIBUTES
  call map
  xor a
  ld h,$9c
  ld de,TITLE_BLANK
  call map
  ld a,1
  ld h,$9c
  ld de,TITLE_ATTRIBUTES
  call map
title:
  call vblank
  ld hl,TICK
  ld a,[hl]
  inc a
  cp 60
  jr c,.t
  xor a
.t: ld [hl],a
  cp 30
  ld a,$91
  jr c,.on
  ld a,$99
.on: ldh [$ff40],a
  call title_frame
  call keys
  and $09
  jr z,title
  call vblank
  call white
ENDC
menu:
IF GAMES > 1
  ld a,[CUR]
  ld hl,PLAYS
  cp [hl]
  call nz,play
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
  cp GAMES
  jr c,.st
  xor a
  jr .st
.up:
  ld a,[CUR]
  and a
  jr nz,.before
  ld a,GAMES
.before: dec a
.st: ld [CUR],a
  jr menu
ENDC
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
IF GAMES == 1
  jr c,.key
ELSE
  jp c,menu
ENDC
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
IF GAMES == 1
  jr .start
ELSE
  jp menu
ENDC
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
  add a
  ld e,a
  ld d,0
  ld hl,SAVES
  add hl,de
  ld a,[hl+]
  ld [$4000],a
  ld h,[hl]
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
SAVES: db SAVE_LIST                ; for each game: the RAM bank and the page of its save
frame:                            ; one frame, then A = keys newly pressed
  call vblank
keys:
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
vblank:                           ; the music's next step, then wait for the vertical blank
  ld a,[PLAYS]
  call driver
  inc hl
  inc hl
  call sound
sync:
  ldh a,[$ff44]
  cp 144
  jr z,sync
.w: ldh a,[$ff44]
  cp 144
  jr nz,.w
  ret
; A = game. Starts the music of its title screen.
play:
  ld [PLAYS],a
  xor a
  ldh [$ff26],a
  ld hl,$de00                     ; where the sound code of these games has its memory, apart from high RAM
.w: xor a
  ld [hl+],a
  ld a,h
  cp $e0
  jr nz,.w
  ld c,$80
  xor a
.h: ldh [c],a
  inc c
  bit 7,c
  jr nz,.h
  ld hl,REGISTERS
.r: ld a,[hl+]
  ld c,a
  ld a,[hl+]
  ldh [c],a
  ld a,c
  cp $1a
  jr nz,.r
  ld a,[PLAYS]
  call driver
  push hl
  call sound
  pop hl
  ld bc,4
  add hl,bc
  ld a,[hl+]
  ld d,[hl]
  inc hl
  ld e,a
  ld a,[hl]
  ld [de],a
  ret
REGISTERS: db $26,$8f,$24,$77,$25,$ff,$10,$08,$11,$80,$1a,$80       ; what TaleSpin sets outside its sound code
; A = game. Maps its sound code's bank, and HL = its row behind the bank.
driver:
  ld c,a
  add a
  add a
  add a
  ld c,a
  ld b,0
  ld hl,DRIVERS
  add hl,bc
  ld a,[hl+]
  ld [$2000],a
  ret
sound:                            ; call the address at HL, then map the bank from before
  ld a,[hl+]
  ld h,[hl]
  ld l,a
  call .hl
  ld a,[BANKED]
  jr map_bank.now
.hl: jp hl
map_bank:
  ld [BANKED],a
.now: ld [$2000],a
  ret
; For each game: the bank of its sound code, the routines that start it and that play a frame, and where to write which song number
DRIVERS: db DRIVER_LIST
white:                            ; all background palettes, in the vertical blank
  ld a,$80
  ldh [$ff68],a
  ld b,64
  ld a,$ff
.p: ldh [$ff69],a
  dec b
  jr nz,.p
  ret
IF GAMES > 1
; Show the title screen's colors during a frame, from the start of the vertical blank up to line MOVING (hicolor.py). At double speed, a
; line leaves 142 cycles between two times that the LCD reads the palettes, and four of them take 112. They have to stay in step with
; the lines, so interrupts stay off, and halt waits for each horizontal blank.
title_frame:
  ld [RETURN],sp
  ld sp,TITLE_COLORS
  ld hl,$ff69
  ld a,$80                        ; all eight palettes for the first line
  ldh [$ff68],a
  ld b,32
.first:
  pop de
  ld [hl],e
  ld [hl],d
  dec b
  jr nz,.first
  ld a,$80|32                     ; from here on, the address goes round: 4-7, 0-3, and so on
  ldh [$ff68],a
  ld a,%00001000                  ; horizontal blank
  ldh [$ff41],a
  ld a,%00000010
  ldh [$ffff],a
  ld b,MOVING
  xor a
  ldh [$ff0f],a
.line:
  halt
  nop
  ldh [$ff0f],a
REPT 16
  pop de
  ld [hl],e
  ld [hl],d
ENDR
  dec b
  jr nz,.line
  ldh [$ffff],a
  ldh [$ff41],a
  ldh [$ff0f],a
  ld a,[RETURN]
  ld l,a
  ld a,[RETURN+1]
  ld h,a
  ld sp,hl
  ret
ENDC
; A = picture. Loads it in five frames and shows it in the sixth.
show:
  add PIX
  call map_bank
  ld d,$40
  ld a,[BUF]
  call tiles
  ld a,[BUF]                      ; the map, then its attributes
  add a
  add a
  add $98
  ld h,a
  push hl
  xor a
  ld de,$5000
  call map
  pop hl
  ld de,$5240
  ld a,[BUF]
  and a
  jr z,.a
  ld de,$5480
.a: ld a,1
  call map
  call vblank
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
tiles:                            ; 256 tiles from D00 to bank A of video RAM, in three frames
  ldh [$ff4f],a
  ld e,0
  ld h,$80
  ld b,96
  call dma
  ld a,d
  add 6
  ld d,a
  ld h,$86
  ld b,96
  call dma
  ld a,d
  add 6
  ld d,a
  ld h,$8c
  ld b,64
  jr dma
map:                              ; a map from DE to H00 in bank A
  ldh [$ff4f],a
  ld b,36
  call dma
  xor a
  ldh [$ff4f],a
  ret
dma:                              ; DE to H00 in video RAM, B blocks of 16 bytes, in the next vertical blank
  push hl
  push de
  push bc
  call vblank
  pop bc
  pop de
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
  assert CODE_END-main < STACK-$80-main
ENDL
