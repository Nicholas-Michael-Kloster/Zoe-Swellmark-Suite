; Zoe Swellmark Autonomy Console 64 - MOS 6502/6510 Machine Code Engine
; Originates at $C000 (49152). Non-clinical computational research instrumentation.

ZP_PTR_LO   = $FB
ZP_PTR_HI   = $FC
ZP_N_LO     = $FD
ZP_N_HI     = $FE

        .org $C000
        JMP CountAboveThresh    ; $C000..$C002 (SYS 49152)
        JMP ComputeKUniform     ; $C003..$C005 (SYS 49155)
        .ascii "AC64"           ; $C006..$C009
        .byte 0, 0, 0, 0, 0, 0  ; $C00A..$C00F

DATA_PTR_LO: .byte 0            ; $C010
DATA_PTR_HI: .byte 0            ; $C011
N_LO:        .byte 0            ; $C012
N_HI:        .byte 0            ; $C013
THRESH_VAL:  .byte 0            ; $C014
COUNT_LO:    .byte 0            ; $C015
COUNT_HI:    .byte 0            ; $C016
K_SUM_LO:    .byte 0            ; $C017
K_SUM_HI:    .byte 0            ; $C018
K_SCALED:    .byte 0            ; $C019
K_PCT:       .byte 0            ; $C01A
F_TABLE:     .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0  ; $C01B..$C025 (11 bytes)

; 10-byte scratchpad ($C026..$C02F)
NUM_LO:      .byte 0            ; $C026
NUM_MID:     .byte 0            ; $C027
NUM_HI:      .byte 0            ; $C028
REM_LO:      .byte 0            ; $C029
REM_HI:      .byte 0            ; $C02A
K_IDX:       .byte 0            ; $C02B
BIT_CNT:     .byte 0            ; $C02C
MUL_A:       .byte 0            ; $C02D
MUL_LO:      .byte 0            ; $C02E
MUL_HI:      .byte 0            ; $C02F

; 11-point uniform threshold grid ($C030..$C03A)
THRESH_TABLE:
        .byte 0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255

        .org $C040

; ---------------------------------------------------------------------------
; CountAboveThresh:
; Counts bytes strictly > THRESH_VAL across full 16-bit N ($C012/$C013)
; starting at DATA_PTR ($C010/$C011), storing 16-bit result in COUNT_LO/HI.
; Preserves $C010..$C014.
; ---------------------------------------------------------------------------
CountAboveThresh:
        CLD
        LDA #$00
        STA COUNT_LO
        STA COUNT_HI

        LDA DATA_PTR_LO
        STA ZP_PTR_LO
        LDA DATA_PTR_HI
        STA ZP_PTR_HI

        LDA N_LO
        STA ZP_N_LO
        LDA N_HI
        STA ZP_N_HI

        LDX ZP_N_HI
        BEQ cat_rem_check

cat_page_loop:
        LDY #$00
cat_page_byte:
        LDA (ZP_PTR_LO),Y
        CMP THRESH_VAL
        BCC cat_page_next       ; byte < THRESH_VAL
        BEQ cat_page_next       ; byte == THRESH_VAL (strict > required)
        INC COUNT_LO
        BNE cat_page_next
        INC COUNT_HI
cat_page_next:
        INY
        BNE cat_page_byte
        INC ZP_PTR_HI
        DEX
        BNE cat_page_loop

cat_rem_check:
        LDX ZP_N_LO
        BEQ cat_done
        LDY #$00
cat_rem_loop:
        LDA (ZP_PTR_LO),Y
        CMP THRESH_VAL
        BCC cat_rem_next
        BEQ cat_rem_next
        INC COUNT_LO
        BNE cat_rem_next
        INC COUNT_HI
cat_rem_next:
        INY
        DEX
        BNE cat_rem_loop

cat_done:
        RTS

; ---------------------------------------------------------------------------
; ComputeKUniform:
; Computes 11-point F_k = (count_k * 255) / N using 24-bit unsigned math,
; K_SUM = sum(F_0..F_10), K_SCALED = K_SUM / 11, K_PCT = (K_SCALED * 100) / 255.
; Guards N == 0 safely.
; ---------------------------------------------------------------------------
ComputeKUniform:
        CLD
        LDA #$00
        STA K_SUM_LO
        STA K_SUM_HI
        STA K_SCALED
        STA K_PCT

        LDX #$00
cku_zero_f:
        STA F_TABLE,X
        INX
        CPX #$0B
        BNE cku_zero_f

        LDA N_LO
        ORA N_HI
        BNE cku_nonempty
        RTS

cku_nonempty:
        LDA #$00
        STA K_IDX

cku_k_loop:
        LDX K_IDX
        LDA THRESH_TABLE,X
        STA THRESH_VAL
        JSR CountAboveThresh

        ; 24-bit product NUM = COUNT * 255 = (COUNT << 8) - COUNT
        SEC
        LDA #$00
        SBC COUNT_LO
        STA NUM_LO
        LDA COUNT_LO
        SBC COUNT_HI
        STA NUM_MID
        LDA COUNT_HI
        SBC #$00
        STA NUM_HI

        ; 24-bit unsigned division: NUM / N -> quotient in NUM_LO (0..255)
        LDA #$00
        STA REM_LO
        STA REM_HI
        LDA #$18                ; 24 bits
        STA BIT_CNT

cku_div24_loop:
        ASL NUM_LO
        ROL NUM_MID
        ROL NUM_HI
        ROL REM_LO
        ROL REM_HI
        BCS cku_div24_sub       ; 17th bit set -> remainder >= 65536 >= N

        LDA REM_HI
        CMP N_HI
        BCC cku_div24_next
        BNE cku_div24_sub
        LDA REM_LO
        CMP N_LO
        BCC cku_div24_next

cku_div24_sub:
        SEC
        LDA REM_LO
        SBC N_LO
        STA REM_LO
        LDA REM_HI
        SBC N_HI
        STA REM_HI
        INC NUM_LO

cku_div24_next:
        DEC BIT_CNT
        BNE cku_div24_loop

        ; Store F_k and add to 16-bit K_SUM
        LDA NUM_LO
        LDX K_IDX
        STA F_TABLE,X

        CLC
        ADC K_SUM_LO
        STA K_SUM_LO
        BCC cku_no_sum_carry
        INC K_SUM_HI
cku_no_sum_carry:
        INC K_IDX
        LDA K_IDX
        CMP #$0B
        BEQ cku_k_done
        JMP cku_k_loop
cku_k_done:

        ; K_SCALED = K_SUM / 11 (16-bit / 8-bit)
        LDA K_SUM_LO
        STA NUM_LO
        LDA K_SUM_HI
        STA NUM_MID
        LDA #$00
        STA REM_LO
        LDA #$10                ; 16 bits
        STA BIT_CNT

cku_div11_loop:
        ASL NUM_LO
        ROL NUM_MID
        ROL REM_LO
        BCS cku_div11_sub
        LDA REM_LO
        CMP #$0B
        BCC cku_div11_next
cku_div11_sub:
        SEC
        LDA REM_LO
        SBC #$0B
        STA REM_LO
        INC NUM_LO
cku_div11_next:
        DEC BIT_CNT
        BNE cku_div11_loop

        LDA NUM_LO
        STA K_SCALED

        ; MUL_HI:MUL_LO = K_SCALED * 100
        LDA #$00
        STA MUL_LO
        STA MUL_HI
        LDA #$64
        STA MUL_A
        LDA #$08
        STA BIT_CNT

cku_mul100_loop:
        ASL MUL_LO
        ROL MUL_HI
        ASL MUL_A
        BCC cku_mul100_next
        CLC
        LDA MUL_LO
        ADC K_SCALED
        STA MUL_LO
        BCC cku_mul100_next
        INC MUL_HI
cku_mul100_next:
        DEC BIT_CNT
        BNE cku_mul100_loop

        ; K_PCT = (K_SCALED * 100) / 255
        LDA #$00
        STA REM_LO
        LDA #$10
        STA BIT_CNT

cku_div255_loop:
        ASL MUL_LO
        ROL MUL_HI
        ROL REM_LO
        BCS cku_div255_sub
        LDA REM_LO
        CMP #$FF
        BCC cku_div255_next
cku_div255_sub:
        SEC
        LDA REM_LO
        SBC #$FF
        STA REM_LO
        INC MUL_LO
cku_div255_next:
        DEC BIT_CNT
        BNE cku_div255_loop

        LDA MUL_LO
        STA K_PCT
        RTS
