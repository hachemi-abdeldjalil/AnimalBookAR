import 'package:flutter/material.dart';

import '../l10n.dart';
import '../progress.dart';
import '../speech.dart';
import '../ui.dart';
import 'home_screen.dart' show ink;

/// Mixing paints (Colors book, no camera): tap two paint pots, they pour into
/// the bowl and make a new colour, which is named aloud.
class MixGame extends StatefulWidget {
  const MixGame({super.key, required this.progress});
  final Progress progress;

  @override
  State<MixGame> createState() => _MixGameState();
}

class _Paint {
  const _Paint(this.id, this.color, this.en, this.fr, this.ar);
  final String id;
  final Color color;
  final String en, fr, ar;
  String name(Lang l) => switch (l) { Lang.en => en, Lang.fr => fr, Lang.ar => ar };
}

const _pots = [
  _Paint('red', Color(0xFFE53935), 'red', 'le rouge', 'الأحمر'),
  _Paint('yellow', Color(0xFFFDD835), 'yellow', 'le jaune', 'الأصفر'),
  _Paint('blue', Color(0xFF1E88E5), 'blue', 'le bleu', 'الأزرق'),
  _Paint('white', Color(0xFFF5F5F5), 'white', 'le blanc', 'الأبيض'),
];

const _results = {
  'red+yellow': _Paint('orange', Color(0xFFFB8C00), 'orange', "l'orange", 'البرتقالي'),
  'blue+yellow': _Paint('green', Color(0xFF43A047), 'green', 'le vert', 'الأخضر'),
  'blue+red': _Paint('purple', Color(0xFF8E24AA), 'purple', 'le violet', 'البنفسجي'),
  'red+white': _Paint('pink', Color(0xFFEC6FA9), 'pink', 'le rose', 'الوردي'),
  'blue+white': _Paint('lightblue', Color(0xFF90CAF9), 'light blue', 'le bleu clair', 'الأزرق الفاتح'),
  'white+yellow': _Paint('lightyellow', Color(0xFFFFF59D), 'light yellow', 'le jaune clair', 'الأصفر الفاتح'),
};

class _MixGameState extends State<MixGame> {
  final List<_Paint> _picked = [];

  _Paint? get _result {
    if (_picked.length < 2) return null;
    final ids = [_picked[0].id, _picked[1].id]..sort();
    return _results[ids.join('+')];
  }

  void _tap(_Paint p) {
    setState(() {
      if (_picked.length == 2) _picked.clear();
      if (_picked.contains(p)) {
        _picked.remove(p);
      } else {
        _picked.add(p);
      }
    });
    final r = _result;
    final lang = widget.progress.lang;
    if (r != null) {
      final s = widget.progress.s;
      final text = s.mixResult(_cap(_picked[0].name(lang)), _picked[1].name(lang), r.name(lang));
      Speech.instance.say(text, lang);
    } else {
      Speech.instance.say(_cap(p.name(lang)), lang);
    }
  }

  String _cap(String t) => t.isEmpty ? t : t[0].toUpperCase() + t.substring(1);

  @override
  Widget build(BuildContext context) {
    final s = widget.progress.s;
    final lang = widget.progress.lang;
    final r = _result;
    Color? at(int i) => _picked.length > i ? _picked[i].color : null;
    return GameScaffold(
      title: s.mixGame,
      hint: s.mixPick,
      color: AppColors.grape,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(18, 18, 18, 22),
        child: Column(children: [
          // the bowl: two drops above it, the mix inside
          Expanded(
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(16, 20, 16, 16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(28),
                border: Border.all(color: AppColors.line),
              ),
              child: Column(children: [
                Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                  _Drop(color: at(0)),
                  const Padding(
                      padding: EdgeInsets.symmetric(horizontal: 18),
                      child: Icon(Icons.add_rounded, size: 34, color: ink)),
                  _Drop(color: at(1)),
                ]),
                const SizedBox(height: 8),
                Expanded(
                  child: TweenAnimationBuilder<double>(
                    key: ValueKey('fill-${_picked.length}-${r?.id}'),
                    tween: Tween(begin: _picked.isEmpty ? 0 : (_picked.length - 1) / 2, end: _picked.length / 2),
                    duration: const Duration(milliseconds: 700),
                    curve: Curves.easeOutCubic,
                    builder: (context, v, _) => CustomPaint(
                      key: const Key('mix-result'),
                      size: Size.infinite,
                      painter: _BowlPainter(fill: v, color: r?.color ?? at(0)),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  height: 60,
                  child: Center(
                    child: r == null
                        ? null
                        : FadeSlideIn(
                            key: ValueKey(r.id),
                            child: Text(
                              s.mixResult(_cap(_picked[0].name(lang)), _picked[1].name(lang), r.name(lang)),
                              key: const Key('mix-text'),
                              textAlign: TextAlign.center,
                              style:
                                  const TextStyle(fontSize: 21, fontWeight: FontWeight.w800, color: ink, height: 1.25),
                            ),
                          ),
                  ),
                ),
              ]),
            ),
          ),
          const SizedBox(height: 20),
          Row(children: [
            for (final (i, p) in _pots.indexed) ...[
              if (i > 0) const SizedBox(width: 10),
              Expanded(child: _pot(p, lang)),
            ],
          ]),
        ]),
      ),
    );
  }

  /// A paint pot: a tin with its paint showing at the top.
  Widget _pot(_Paint p, Lang lang) {
    final on = _picked.contains(p);
    return Pressable(
      key: Key('pot-${p.id}'),
      onTap: () => _tap(p),
      child: Column(children: [
        AnimatedSlide(
          offset: Offset(0, on ? -0.08 : 0),
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOutBack,
          child: AspectRatio(aspectRatio: 0.92, child: CustomPaint(painter: _PotPainter(p.color, on))),
        ),
        const SizedBox(height: 6),
        Text(_cap(p.name(lang).replaceFirst(RegExp(r"^(le |l')"), '').replaceFirst('ال', '')),
            style: const TextStyle(fontWeight: FontWeight.w800, color: ink)),
      ]),
    );
  }
}

/// A drop of paint, or an empty place for one.
class _Drop extends StatelessWidget {
  const _Drop({required this.color});
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 420),
      curve: Curves.easeOutBack,
      width: 74,
      height: 74,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: color ?? AppColors.sand,
        border: Border.all(color: color == null ? AppColors.line : const Color(0x26000000), width: 3),
      ),
      child: color == null ? const Icon(Icons.water_drop_rounded, color: AppColors.faint, size: 30) : null,
    );
  }
}

/// A glass bowl, filled up to [fill] (0..1) with [color].
class _BowlPainter extends CustomPainter {
  const _BowlPainter({required this.fill, required this.color});
  final double fill;
  final Color? color;

  @override
  void paint(Canvas canvas, Size size) {
    final w = (size.width * 0.86).clamp(0.0, size.height * 1.7), h = w * 0.56;
    final c = Offset(size.width / 2, (size.height - h) / 2);
    final rim = Rect.fromCenter(center: c, width: w, height: w * 0.16);
    final bowl = Path()
      ..moveTo(rim.left, c.dy)
      ..cubicTo(rim.left, c.dy + h * 0.75, c.dx - w * 0.26, c.dy + h, c.dx, c.dy + h)
      ..cubicTo(c.dx + w * 0.26, c.dy + h, rim.right, c.dy + h * 0.75, rim.right, c.dy)
      ..arcTo(rim, 0, 3.14159, false)
      ..close();
    canvas.drawOval(Rect.fromCenter(center: Offset(c.dx, c.dy + h), width: w * 0.6, height: w * 0.07),
        Paint()..color = const Color(0x1A000000));
    canvas.drawPath(bowl, Paint()..color = const Color(0xFFEFF4FA));
    final paintColor = color;
    if (fill > 0 && paintColor != null) {
      final y = c.dy + h * (0.86 - 0.72 * fill);
      canvas.save();
      canvas.clipPath(bowl);
      canvas.drawRect(Rect.fromLTRB(rim.left, y, rim.right, c.dy + h), Paint()..color = paintColor);
      // the paint's surface, a little lighter: as wide as the bowl is there
      final t = (y - c.dy) / h;
      final half = w / 2 * (1 - t * t * t * 0.9 - t * 0.12);
      canvas.drawOval(Rect.fromCenter(center: Offset(c.dx, y), width: half * 2, height: w * 0.12),
          Paint()..color = Color.lerp(paintColor, Colors.white, 0.3)!);
      canvas.restore();
    }
    final edge = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..color = const Color(0xFFC5D0DE);
    canvas.drawPath(bowl, edge);
    canvas.drawOval(rim, edge);
    // light on the glass
    canvas.drawArc(
        Rect.fromLTWH(rim.left + w * 0.09, c.dy - h * 0.35, w * 0.5, h * 1.1),
        2.2,
        0.55,
        false,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = w * 0.025
          ..strokeCap = StrokeCap.round
          ..color = const Color(0xB3FFFFFF));
  }

  @override
  bool shouldRepaint(_BowlPainter old) => old.fill != fill || old.color != color;
}

class _PotPainter extends CustomPainter {
  const _PotPainter(this.color, this.on);
  final Color color;
  final bool on;

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width, h = size.height;
    final body = RRect.fromRectAndCorners(Rect.fromLTRB(w * 0.08, h * 0.16, w * 0.92, h * 0.98),
        bottomLeft: Radius.circular(w * 0.16), bottomRight: Radius.circular(w * 0.16));
    canvas.drawRRect(body.shift(const Offset(0, 4)), Paint()..color = const Color(0x1F000000));
    canvas.drawRRect(
        body,
        Paint()
          ..shader = const LinearGradient(colors: [Color(0xFFDDE4EC), Color(0xFFFFFFFF), Color(0xFFC9D2DD)])
              .createShader(body.outerRect));
    canvas.drawRRect(
        body,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = on ? 3 : 1.5
          ..color = on ? AppColors.ink : const Color(0xFFAFBAC7));
    // the label, then the paint at the top and one drip
    final paint = Paint()..color = color;
    canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTRB(w * 0.08, h * 0.48, w * 0.92, h * 0.8), Radius.zero), paint);
    canvas.drawRRect(
        RRect.fromRectAndRadius(Rect.fromLTRB(w * 0.62, h * 0.16, w * 0.76, h * 0.42), Radius.circular(w * 0.07)),
        paint);
    final top = Rect.fromLTRB(w * 0.08, h * 0.05, w * 0.92, h * 0.28);
    canvas.drawOval(top, paint);
    canvas.drawOval(
        top,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = on ? 4 : 3
          ..color = on ? AppColors.ink : const Color(0xFFAFBAC7));
  }

  @override
  bool shouldRepaint(_PotPainter old) => old.color != color || old.on != on;
}
