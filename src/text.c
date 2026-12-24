/* Replacement text renderer for Atelier Marie (PS1): proportional ASCII font + word wrap.
   render() replaces FUN_800568a0, reveal() replaces FUN_80056f18. */
typedef unsigned char u8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32;
typedef struct { const u8 *str; s16 w, lines, x, y, xsp, ysp, tcol, trow; u16 page, clut; u8 r, g, b; } TextObj;
typedef struct { s16 x, y, w, h; } RECT;
#define DrawSync    ((void (*)(int))0x8008f054)
#define LoadImage   ((void (*)(RECT *, void *))0x8008f318)
#define KanjiIdx    ((int (*)(int))0x8008e530)
#define SetDrawMode ((void (*)(void *, int, int, int, int))0x8008fee8)
#define KANA  ((const u16 *)0x800a88bc)   /* 28 bytes/glyph */
#define KANJI ((const u16 *)0x800abcb4)   /* 26 bytes/glyph */
#define CELL 14
__asm__(".section .text.entry,\"ax\"\n.set noreorder\nj render\nnop\nj reveal\nnop\n.set reorder\n.text");
#include "font.h"   /* font_w[95], font_rows[95][13] (bit15 = leftmost pixel) */
static u16 mask[32][19];   /* per texture page/row: which cells hold ink */
static const u16 ranges[] = {0x8140, 0x8180, 0x824f, 0x8281, 0x8340, 0x8380, 0x8440, 0x8480, 0x8740, 0x8780, 0x889f};
static const u16 bases[] = {0, 0x3f, 0xcb, 0xfc, 0x178, 0x1b7, 0x234, 0x273, 0x468, 0x4a7};

/* draw one glyph (13 rows) at screen x; texture skips 2 texels per 14px cell */
static void blit(u16 *buf, int stride, int x, const u16 *rows, int swap) {
    for (int r = 0; r < 13; r++, buf += stride) {
        u32 bits = rows[r];
        if (swap) bits = ((bits & 0xff) << 8) | (bits >> 8);
        for (int p = x; bits; p++, bits = (bits << 1) & 0xffff)
            if (bits & 0x8000) {
                int t = p + (p / CELL) * 2;
                buf[t >> 2] |= (r + 1) << ((t & 3) * 4);
            }
    }
}

static int layout(const u8 **ps, u16 *buf, int stride, int W) {
    const u8 *s = *ps; int x = 0;
    for (;;) {
        u32 c = *s;
        if (!c) break;
        if (c == '\n') { s++; break; }
        if (c >= 0x80) {
            u32 code = (c << 8) | s[1];
            if (!s[1]) { s++; break; }
            if (code == 0x818f) { s += 2; break; }
            if (code == 0x8140 || (code >= 0x824f && code <= 0x8258)) {   /* runtime-formatted numbers */
                int g = code == 0x8140 ? 0 : code - 0x824f + ('0' - ' ');
                if (x + font_w['0' - ' '] > W) break;
                blit(buf, stride, x, font_rows[g], 0); x += font_w['0' - ' ']; s += 2; continue;
            }
            if (x + CELL > W) { if (s[0] == 0x81 && s[1] == 0x8f) s += 2; break; }
            const u16 *g;
            if (code < 0x8800) { int i = 0; while (ranges[i + 1] <= code) i++; g = KANA + (bases[i] + code - ranges[i]) * 14; }
            else { int k = KanjiIdx(code); g = k < 0 ? KANA : KANJI + k * 13; }
            blit(buf, stride, x, g, 1); x += CELL; s += 2;
            if (x + CELL > W && s[0] == 0x81 && s[1] == 0x8f) { s += 2; break; }   /* original: full line swallows newline */
            continue;
        }
        if (c == 0x7f) { s++; continue; }   /* zero-width pad (keeps template offsets) */
        if (c < ' ') c = '?';
        if (c == ' ') {
            int ww = font_w[0]; const u8 *q = s + 1;
            while (*q > ' ' && *q < 0x7f) ww += font_w[*q++ - ' '];
            if (x && x + ww > W) { s++; break; }
            x += font_w[0]; s++; continue;
        }
        if (x && x + font_w[c - ' '] > W) break;
        blit(buf, stride, x, font_rows[c - ' '], 0); x += font_w[c - ' ']; s++;
    }
    *ps = s; return x;
}

void render(TextObj *t) {
    u16 buf[13 * 64]; RECT rc; const u8 *s = t->str;
    int w = t->w > 16 ? 16 : t->w, stride = w * 4;
    u16 *m = mask[t->page & 31];
    rc.x = (t->page & 0xf) * 0x40 + t->tcol * 4; rc.y = (t->page & 0x10) * 0x10 + t->trow * 13; rc.w = stride; rc.h = 13;
    for (int line = 0; line < t->lines; line++, rc.y += 13) {
        int px = 0, row = t->trow + line;
        if (s && *s) {
            for (int i = 0; i < stride * 13; i++) buf[i] = 0;
            px = layout(&s, buf, stride, w * CELL);
            DrawSync(0); LoadImage(&rc, buf);
        }
        if (row >= 0 && row < 19) {
            u32 all = ((1u << w) - 1) << t->tcol, on = ((1u << ((px + CELL - 1) / CELL)) - 1) << t->tcol;
            m[row] = (m[row] & ~all) | on;
        }
    }
    DrawSync(0);
}

void reveal(TextObj *t, u8 *prims, int count) {
    int n = 0; u16 *m = mask[t->page & 31];
    count = (s16)count;
    for (int r = t->trow; r < t->trow + t->lines; r++)
        for (int c = t->tcol; c < t->tcol + t->w; c++) {
            int idx = c + r * 16; u8 *p = prims + idx * 0x14;
            s16 *flag = (s16 *)(prims + 0x2f8c + idx * 2);
            if (r >= 0 && r < 19 && c < 16 && ((m[r] >> c) & 1) && n < count) {
                p[4] = t->r; p[5] = t->g; p[6] = t->b;
                *(s16 *)(p + 8) = t->x + (c - t->tcol) * CELL;
                *(s16 *)(p + 10) = t->y + (r - t->trow) * (t->ysp + 14) + 1;
                *(u16 *)(p + 0xe) = t->clut;
                *(s16 *)(p + 0x17c8) = *(s16 *)(p + 8);
                *(s16 *)(p + 0x17ca) = *(s16 *)(p + 10) + 1;
                *(u16 *)(p + 0x17ce) = t->clut;
                *flag = 1; n++;
            } else *flag = 0;
        }
    SetDrawMode(prims + 0x2f80, 0, 0, t->page, 0);
}
