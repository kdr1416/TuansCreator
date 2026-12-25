import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { FONT, MontserratFont } from "../layers/Punchy";

// Review-only demo: B-roll minh hoạ 2.5D theo phong cách tham khảo của Owner (video "tv bụng", 11/12/2026):
// vector bán tả thực, viền nâu sẫm mảnh, da đào đổ bóng 1–2 lớp, đồ tập đen, thẻ nền mint trên nền lưới,
// tiêu đề hai màu viền trắng, nhãn viên thuốc có đường dẫn. Chữ là mẫu, không phải dữ kiện.
// Chiều sâu: trong thẻ có 3 lớp parallax (nền, nhân vật, lớp gần) + camera đẩy vào chậm.
export const FIGURE_DEMO_FRAMES = 150;

const SKIN = { hi: "#FAD9C2", base: "#F4BE9C", shade: "#E19E7A", deep: "#C97F5E", line: "#7A4636" };
const HAIR = { hi: "#46506A", base: "#1F2433", line: "#0E1118" };
const CLOTH = { hi: "#454A53", base: "#24272D", shade: "#121418", line: "#08090B" };
const SHOE = { base: "#F7F7F4", shade: "#D5D9DD", line: "#5C6168" };
const MINT = "#D6EEE2";
const GREEN = "#1B6B47";
const ORANGE = "#E8901C";

const ease = Easing.bezier(0.33, 0, 0.2, 1);
const ln = (c: string, w = 2.6) => ({ stroke: c, strokeWidth: w, strokeLinejoin: "round" as const, strokeLinecap: "round" as const });

// Khung thẻ (toạ độ toàn khung 1080×1920)
const CARD = { x: 90, y: 400, w: 900, h: 1160, r: 44, b: 14 };

const Defs: React.FC = () => (
  <defs>
    <clipPath id="cardClip">
      <rect x={CARD.x + CARD.b} y={CARD.y + CARD.b} width={CARD.w - 2 * CARD.b} height={CARD.h - 2 * CARD.b} rx={CARD.r - CARD.b} />
    </clipPath>
    <linearGradient id="skinG" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor={SKIN.hi} />
      <stop offset="0.5" stopColor={SKIN.base} />
    </linearGradient>
    <linearGradient id="clothG" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stopColor={CLOTH.hi} />
      <stop offset="0.45" stopColor={CLOTH.base} />
    </linearGradient>
    <radialGradient id="hairG" cx="0.4" cy="0.3" r="0.8">
      <stop offset="0" stopColor={HAIR.hi} />
      <stop offset="0.6" stopColor={HAIR.base} />
    </radialGradient>
    <radialGradient id="glowBg" cx="0.5" cy="0.4" r="0.6">
      <stop offset="0" stopColor="#F2FBF6" />
      <stop offset="1" stopColor={MINT} />
    </radialGradient>
    <radialGradient id="contact" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stopColor="#3E6B57" stopOpacity="0.35" />
      <stop offset="1" stopColor="#3E6B57" stopOpacity="0" />
    </radialGradient>
    <filter id="cardShadow" x="-10%" y="-10%" width="120%" height="120%">
      <feDropShadow dx="0" dy="14" stdDeviation="18" floodColor="#2F4A3E" floodOpacity="0.18" />
    </filter>
    <filter id="grain" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="7" />
      <feColorMatrix values="0 0 0 0 0.3  0 0 0 0 0.35  0 0 0 0 0.3  0 0 0 0.9 -0.25" />
    </filter>
  </defs>
);

const PageBg: React.FC = () => (
  <g>
    <rect width="1080" height="1920" fill="#EDF1EE" />
    {Array.from({ length: 11 }, (_, i) => <path key={`v${i}`} d={`M ${i * 108} 0 L ${i * 108} 1920`} {...ln("#DCE3DF", 2)} />)}
    {Array.from({ length: 18 }, (_, i) => <path key={`h${i}`} d={`M 0 ${i * 108} L 1080 ${i * 108}`} {...ln("#DCE3DF", 2)} />)}
  </g>
);

// Lớp xa trong thẻ: nền mint, vệt sáng, bóng sàn.
const CardBack: React.FC = () => (
  <g>
    <rect x="0" y="300" width="1080" height="1400" fill="url(#glowBg)" />
    <ellipse cx="545" cy="1516" rx="230" ry="26" fill="url(#contact)" />
  </g>
);

// Lấp lánh + vạch rung (phong cách tham khảo).
const Sparkle: React.FC<{ x: number; y: number; s: number; o: number }> = ({ x, y, s, o }) => (
  <path transform={`translate(${x} ${y}) scale(${s})`} opacity={o} fill="#FFFFFF"
    d="M 0 -20 Q 3 -3 20 0 Q 3 3 0 20 Q -3 3 -20 0 Q -3 -3 0 -20 Z" />
);

const Figure: React.FC<{ breathe: number; wisp: number }> = ({ breathe, wisp }) => {
  const sk = ln(SKIN.line);
  const cl = ln(CLOTH.line);
  return (
    <g>
      {/* giày thể thao trắng */}
      <path d="M 456 1546 L 504 1546 C 510 1568 516 1590 516 1606 C 490 1614 456 1614 432 1610 C 424 1600 432 1586 448 1578 Z" fill={SHOE.base} {...ln(SHOE.line)} />
      <path d="M 432 1600 C 456 1606 492 1606 516 1598 L 516 1608 C 490 1616 456 1616 432 1610 Z" fill={SHOE.shade} />
      <path d="M 466 1560 L 498 1556 M 462 1570 L 500 1566" {...ln(SHOE.line, 2)} />
      <path d="M 598 1546 L 642 1546 C 650 1566 664 1580 672 1594 C 674 1604 668 1612 650 1612 C 624 1612 600 1610 590 1606 C 588 1590 592 1566 598 1546 Z" fill={SHOE.base} {...ln(SHOE.line)} />
      <path d="M 590 1600 C 620 1606 650 1606 672 1600 L 670 1610 C 648 1616 616 1614 590 1608 Z" fill={SHOE.shade} />
      <path d="M 604 1560 L 636 1558 M 604 1570 L 642 1570" {...ln(SHOE.line, 2)} />

      {/* cổ, vai, thân (da) */}
      <path d="M 522 556 C 524 584 520 600 512 612 C 478 626 432 628 406 642 C 382 656 372 680 374 704 L 432 704 C 420 750 418 790 430 820 C 444 850 460 868 462 900 C 462 920 452 935 440 950 L 652 950 C 640 935 628 920 628 900 C 630 868 646 850 660 820 C 672 790 670 750 660 704 L 712 704 C 714 680 706 656 684 644 C 656 628 606 626 570 612 C 562 600 558 584 560 556 Z" fill="url(#skinG)" {...sk} />
      <path d="M 522 566 C 534 592 552 592 560 568 L 562 598 C 548 608 534 608 522 600 Z" fill={SKIN.shade} />
      {/* mảng tối thân phải, cơ bụng, rốn */}
      <path d="M 628 820 C 646 800 658 780 660 760 C 668 800 664 830 652 850 C 640 870 632 888 632 905 C 632 922 642 936 652 950 L 626 950 C 614 930 608 910 612 885 C 616 860 626 840 628 820 Z" fill={SKIN.shade} />
      <path d="M 545 826 C 543 850 543 876 545 900 M 506 842 C 512 866 514 890 512 916 M 584 842 C 578 866 576 890 578 916" fill="none" {...ln(SKIN.deep, 2)} strokeOpacity="0.45" />
      <path d="M 542 916 C 540 922 544 930 548 926 C 552 920 548 912 542 916 Z" fill={SKIN.deep} />
      <path d="M 530 618 C 520 630 510 636 496 640 M 554 618 C 564 630 574 636 588 640" fill="none" {...ln(SKIN.line, 2)} strokeOpacity="0.55" />

      {/* áo bra thể thao — co nhẹ theo nhịp thở */}
      <g transform={`translate(545 760) scale(${1 + breathe * 0.008} ${1 + breathe * 0.006}) translate(-545 -760)`}>
        <path d="M 470 616 C 482 662 504 690 541 694 C 578 690 600 662 612 616 L 640 640 C 662 690 670 740 664 792 C 640 806 600 812 545 812 C 490 812 448 806 424 792 C 416 740 422 690 444 640 Z" fill="url(#clothG)" {...cl} />
        <path d="M 612 616 L 640 640 C 662 690 670 740 664 792 C 650 798 636 802 622 805 C 636 760 636 700 612 616 Z" fill={CLOTH.shade} />
        <path d="M 428 772 C 470 786 620 786 662 772 L 664 792 C 640 806 600 812 545 812 C 490 812 448 806 424 792 Z" fill={CLOTH.shade} {...cl} />
        <path d="M 456 706 C 470 740 500 756 538 754 M 552 754 C 590 756 620 740 634 706" fill="none" {...ln(CLOTH.hi, 2.5)} strokeOpacity="0.8" />
        <path d="M 476 640 C 482 660 490 674 500 684" fill="none" {...ln(CLOTH.hi, 3)} strokeOpacity="0.6" />
      </g>
      <path d="M 436 816 C 480 826 610 826 654 816" fill="none" {...ln(SKIN.shade, 6)} strokeOpacity="0.7" />

      {/* legging đen cạp cao */}
      <path d="M 438 934 C 410 970 398 1010 400 1060 C 402 1120 420 1170 430 1220 C 438 1290 440 1340 446 1400 C 452 1460 456 1510 460 1550 L 502 1550 C 504 1500 508 1450 512 1400 C 518 1330 528 1260 538 1180 L 545 1112 L 552 1180 C 562 1260 574 1330 582 1400 C 590 1450 598 1500 600 1550 L 642 1550 C 646 1510 650 1460 654 1400 C 660 1330 668 1260 676 1200 C 686 1130 696 1060 692 1010 C 688 980 672 956 652 934 C 610 948 480 948 438 934 Z" fill="url(#clothG)" {...cl} />
      <path d="M 652 934 C 672 956 688 980 692 1010 C 696 1060 686 1130 676 1200 C 668 1260 660 1330 654 1400 C 650 1460 646 1510 642 1550 L 620 1550 C 626 1500 632 1450 636 1400 C 642 1330 652 1260 660 1200 C 670 1130 676 1060 670 1010 C 666 980 650 956 634 940 Z" fill={CLOTH.shade} />
      <path d="M 512 1400 C 508 1450 504 1500 502 1550 L 488 1550 C 492 1500 498 1450 502 1400 C 508 1330 520 1250 532 1180 L 538 1180 C 528 1260 518 1330 512 1400 Z" fill={CLOTH.shade} />
      <path d="M 438 934 C 480 948 610 948 652 934 L 656 966 C 610 980 480 980 434 966 Z" fill={CLOTH.base} {...cl} />
      <path d="M 420 1050 C 416 1120 428 1180 440 1240" fill="none" {...ln(CLOTH.hi, 4)} strokeOpacity="0.7" />
      <path d="M 460 1390 C 470 1396 486 1396 498 1388 M 592 1390 C 604 1396 620 1396 634 1388" fill="none" {...ln(CLOTH.hi, 2)} strokeOpacity="0.5" />

      {/* tay trái buông */}
      <path d="M 410 644 C 384 650 370 672 370 700 C 368 740 368 780 370 820 C 372 850 370 870 372 890 C 376 940 382 990 392 1050 L 418 1048 C 412 990 408 940 406 892 C 404 872 406 850 408 826 C 412 790 420 750 434 716 Z" fill="url(#skinG)" {...sk} />
      <path d="M 434 716 C 420 750 412 790 408 826 C 406 850 404 872 406 892 C 408 940 412 990 418 1048 L 406 1048 C 400 990 396 940 394 892 C 394 870 396 848 398 824 C 404 784 414 748 428 712 Z" fill={SKIN.shade} />
      <path d="M 392 1046 C 380 1068 378 1100 384 1124 C 388 1140 402 1146 410 1134 C 418 1118 422 1088 418 1046 Z" fill={SKIN.base} {...sk} />
      <path d="M 416 1060 C 428 1072 430 1090 422 1102" fill="none" {...sk} />
      <path d="M 394 1100 L 396 1130 M 403 1104 L 405 1136" fill="none" {...ln(SKIN.line, 2)} strokeOpacity="0.6" />

      {/* tay phải chống hông */}
      <path d="M 676 644 C 700 648 714 668 716 694 C 724 740 748 790 766 836 C 774 858 770 876 756 890 C 736 912 714 936 698 960 L 680 952 C 696 926 716 902 732 878 C 740 866 740 852 734 840 C 716 800 698 764 668 718 Z" fill={SKIN.base} {...sk} />
      <path d="M 716 694 C 724 740 748 790 766 836 C 774 858 770 876 756 890 L 744 880 C 754 866 756 852 750 836 C 734 792 714 748 704 700 Z" fill={SKIN.shade} />
      <path d="M 702 952 C 696 978 686 1000 672 1014 C 662 1022 650 1014 656 1000 C 662 986 670 968 680 946 Z" fill={SKIN.base} {...sk} />
      <path d="M 664 998 L 676 978 M 672 1006 L 684 986" fill="none" {...ln(SKIN.line, 2)} strokeOpacity="0.6" />

      {/* đầu — nghiêng nhẹ, cười */}
      <g transform="translate(0 6) rotate(-3 545 500)">
        <circle cx="484" cy="470" r="34" fill="url(#hairG)" {...ln(HAIR.line)} />
        <path d="M 488 470 C 486 452 492 444 502 440" fill="none" {...ln(HAIR.hi, 2.5)} />
        <path d="M 492 480 C 490 430 520 410 548 412 C 584 414 600 446 598 486 C 598 520 588 548 568 566 C 556 576 536 578 522 568 C 502 552 494 520 492 480 Z" fill="url(#skinG)" {...sk} />
        <path d="M 598 486 C 598 520 588 548 568 566 C 556 576 540 578 528 572 C 556 566 580 540 586 500 Z" fill={SKIN.shade} />
        <ellipse cx="494" cy="510" rx="10" ry="17" fill={SKIN.base} {...sk} />
        {/* mày, mắt mở cười, mũi, miệng, má */}
        <path d="M 504 480 Q 518 472 534 478 M 556 478 Q 572 472 584 481" fill="none" {...ln(HAIR.base, 4)} />
        <path d="M 506 500 Q 519 489 533 499" fill="none" {...ln(HAIR.line, 3.5)} />
        <path d="M 556 499 Q 570 489 583 500" fill="none" {...ln(HAIR.line, 3.5)} />
        <ellipse cx="520" cy="501" rx="5.5" ry="6" fill="#2A1E19" />
        <ellipse cx="570" cy="501" rx="5.5" ry="6" fill="#2A1E19" />
        <circle cx="522" cy="499" r="1.8" fill="#FFFFFF" />
        <circle cx="572" cy="499" r="1.8" fill="#FFFFFF" />
        <path d="M 509 507 Q 520 512 531 507 M 559 507 Q 570 512 581 507" fill="none" {...ln(SKIN.line, 1.6)} strokeOpacity="0.5" />
        <path d="M 546 506 Q 543 526 549 532 Q 554 534 557 530" fill="none" {...ln(SKIN.line, 2.2)} />
        <path d="M 527 547 Q 545 556 563 547 Q 546 572 527 547 Z" fill="#B8524F" {...ln("#7E3431", 2)} />
        <path d="M 531 549 Q 545 554 559 549 L 557 553 Q 545 557 533 553 Z" fill="#FFFFFF" />
        <ellipse cx="510" cy="526" rx="14" ry="9" fill="#EF7F74" opacity="0.35" />
        <ellipse cx="580" cy="526" rx="14" ry="9" fill="#EF7F74" opacity="0.35" />
        {/* tóc chải ra sau, mái lệch, lọn bay */}
        <path d="M 488 498 C 476 440 508 402 552 402 C 598 402 614 440 604 492 C 598 466 586 448 566 438 C 540 446 510 462 488 498 Z" fill="url(#hairG)" {...ln(HAIR.line)} />
        <path d="M 514 432 C 534 422 556 420 576 428 M 500 456 C 516 444 534 438 550 436" fill="none" {...ln(HAIR.hi, 2.5)} />
        <path d={`M 492 488 C ${482 + wisp} 520 ${488 + wisp} 548 ${480 + wisp} 572`} fill="none" {...ln(HAIR.base, 3)} />
      </g>
    </g>
  );
};

// Nhãn viên thuốc + đường dẫn + chấm (như tham khảo).
const Pill: React.FC<{ p: number; text: string; color: string; x: number; y: number; dot: [number, number]; elbow: [number, number] }> =
  ({ p, text, color, x, y, dot, elbow }) => {
    const o = Math.min(1, p * 2);
    const d = `M ${dot[0]} ${dot[1]} L ${elbow[0]} ${elbow[1]} L ${x} ${y}`;
    const len = 400;
    return (
      <g opacity={o}>
        <path d={d} fill="none" {...ln(color, 4)} strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
        <circle cx={dot[0]} cy={dot[1]} r="9" fill={color} stroke="#FFFFFF" strokeWidth="4" />
      </g>
    );
  };

const PillText: React.FC<{ p: number; text: string; color: string; x: number; y: number; anchor: "left" | "right" }> = ({ p, text, color, x, y, anchor }) => {
  const s = interpolate(p, [0.4, 1], [0.85, 1], { extrapolateLeft: "clamp" });
  return (
    <div style={{ position: "absolute", top: y - 38, [anchor]: anchor === "left" ? x : 1080 - x, opacity: interpolate(p, [0.3, 0.7], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
      transform: `scale(${s})`, transformOrigin: anchor === "left" ? "left center" : "right center",
      background: color, color: "#FFFFFF", fontFamily: FONT, fontWeight: 700, fontSize: 40, padding: "14px 34px", borderRadius: 40,
      boxShadow: "0 6px 14px rgba(0,0,0,0.15)", whiteSpace: "nowrap" }}>{text}</div>
  );
};

export const FigureDemo: React.FC = () => {
  const f = useCurrentFrame();
  const t = interpolate(f, [0, FIGURE_DEMO_FRAMES], [0, 1], { easing: ease });
  const intro = interpolate(f, [0, 14], [0, 1], { easing: ease, extrapolateRight: "clamp" });
  const zoom = 1 + 0.06 * t;
  const pan = (depth: number) => `translate(${(-depth * (t - 0.5)).toFixed(1)} 0)`;
  const breathe = Math.sin((f / 30) * Math.PI * 0.8);
  const p1 = interpolate(f, [40, 60], [0, 1], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const p2 = interpolate(f, [62, 82], [0, 1], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const tw = (i: number) => 0.4 + 0.6 * Math.abs(Math.sin(f / 12 + i * 1.7));
  // Pill neo toạ độ khung: điểm chấm phải đi theo nhân vật (đã scale + pan), nên tính lại vị trí trên khung.
  const figX = (x: number) => 540 + (((x - 545) * 0.86 + 540 - 540 - 110 * (t - 0.5)) * zoom);
  const figY = (y: number) => 1000 + ((990 + (y - 1010) * 0.86) - 1000) * zoom;
  const waist: [number, number] = [figX(632), figY(890)];
  const abs: [number, number] = [figX(520), figY(870)];
  return (
    <AbsoluteFill style={{ backgroundColor: "#EDF1EE" }}>
      <MontserratFont />
      <svg viewBox="0 0 1080 1920" width="1080" height="1920" style={{ position: "absolute" }}>
        <Defs />
        <PageBg />
        <g opacity={intro} transform={`translate(0 ${(1 - intro) * 30})`}>
          <rect x={CARD.x} y={CARD.y} width={CARD.w} height={CARD.h} rx={CARD.r} fill="#FFFFFF" filter="url(#cardShadow)" />
          <g clipPath="url(#cardClip)">
            <g transform={`translate(540 1000) scale(${zoom}) translate(-540 -1000)`}>
              <g transform={pan(30)}><CardBack /></g>
              <g transform={pan(110)}>
                <g transform="translate(540 990) scale(0.86) translate(-545 -1010)">
                  <Figure breathe={breathe} wisp={Math.sin(f / 16) * 3} />
                </g>
              </g>
              <g transform={pan(220)}>
                <Sparkle x={250} y={640} s={1.1} o={tw(0)} />
                <Sparkle x={830} y={560} s={0.8} o={tw(1)} />
                <Sparkle x={860} y={1120} s={1} o={tw(2)} />
                <Sparkle x={210} y={1260} s={0.7} o={tw(3)} />
              </g>
            </g>
          </g>
          <Pill p={p1} text="" color={ORANGE} x={860} y={1040} dot={waist} elbow={[860, waist[1]]} />
          <Pill p={p2} text="" color={GREEN} x={220} y={780} dot={abs} elbow={[220, abs[1]]} />
        </g>
        <rect width="1080" height="1920" filter="url(#grain)" opacity="0.12" style={{ mixBlendMode: "multiply" }} />
      </svg>

      {/* chữ mẫu: kicker, tiêu đề hai màu viền trắng, chú thích dưới thẻ */}
      <div style={{ position: "absolute", top: 120, width: "100%", textAlign: "center", opacity: intro, fontFamily: FONT }}>
        <div style={{ fontSize: 30, fontWeight: 600, color: "#6B7A72" }}>Dáng đẹp</div>
        <div style={{ fontSize: 96, fontWeight: 900, lineHeight: 1.05, marginTop: 10, letterSpacing: 1,
          WebkitTextStroke: "10px #FFFFFF", paintOrder: "stroke fill", filter: "drop-shadow(0 6px 8px rgba(0,0,0,0.18))" }}>
          <span style={{ color: GREEN }}>EO THON</span><br /><span style={{ color: "#D7261E" }}>BỤNG PHẲNG</span>
        </div>
      </div>
      <div style={{ position: "absolute", top: 1600, left: 108, right: 108, textAlign: "center", opacity: intro, fontFamily: FONT,
        fontSize: 44, fontWeight: 800, color: GREEN, lineHeight: 1.2, textTransform: "uppercase" }}>
        Hình mẫu sau khi giảm mỡ bụng
      </div>
      <PillText p={p1} text="Eo thon gọn" color={ORANGE} x={1080 - 120} y={1040} anchor="right" />
      <PillText p={p2} text="Bụng phẳng" color={GREEN} x={120} y={780} anchor="left" />
    </AbsoluteFill>
  );
};
