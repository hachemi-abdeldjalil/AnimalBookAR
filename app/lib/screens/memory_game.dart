import 'dart:math';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../animals.dart';
import '../l10n.dart';
import '../progress.dart';
import '../speech.dart';
import '../ui.dart';
import 'home_screen.dart' show ink;

/// Memory: 6 pairs, each an animal photo and its name (in a language the
/// child picks). Turn two cards; a match stays open and the name is said
/// aloud. Finishing the board gives a star. No camera needed.
class MemoryGame extends StatefulWidget {
  const MemoryGame({super.key, required this.progress});
  final Progress progress;

  @override
  State<MemoryGame> createState() => _MemoryGameState();
}

class _Card {
  _Card(this.animal, this.isPhoto);
  final Animal animal;
  final bool isPhoto;
  bool open = false;
  bool matched = false;
}

class _MemoryGameState extends State<MemoryGame> {
  late Lang _wordLang = widget.progress.lang;
  List<_Card> _cards = [];
  final List<_Card> _up = [];
  int _moves = 0;
  bool _won = false;

  @override
  void initState() {
    super.initState();
    _deal();
  }

  void _deal() {
    final pick = [...widget.progress.animals]..shuffle(Random());
    final six = pick.take(6);
    _cards = [
      for (final a in six) ...[_Card(a, true), _Card(a, false)]
    ]..shuffle(Random());
    _up.clear();
    _moves = 0;
    _won = false;
  }

  void _tap(_Card c) {
    if (c.open || c.matched || _up.length == 2) return;
    setState(() {
      c.open = true;
      _up.add(c);
    });
    if (_up.length < 2) return;
    _moves++;
    final [a, b] = _up;
    if (a.animal.id == b.animal.id && a.isPhoto != b.isPhoto) {
      Speech.instance.say(a.animal.name(_wordLang), _wordLang);
      setState(() {
        a.matched = b.matched = true;
        _up.clear();
      });
      if (_cards.every((c) => c.matched)) {
        widget.progress.markMemoryWin();
        Future.delayed(const Duration(milliseconds: 400), () {
          if (mounted) setState(() => _won = true);
        });
      }
    } else {
      Future.delayed(const Duration(milliseconds: 900), () {
        if (!mounted) return;
        setState(() {
          a.open = b.open = false;
          _up.clear();
        });
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.progress.s;
    final book = widget.progress.book;
    return GameScaffold(
      title: s.memoryGame,
      hint: s.memoryHint(kind: book.kind),
      color: book.color,
      badge: '${_cards.where((c) => c.matched).length ~/ 2} / ${_cards.length ~/ 2}',
      child: _won
          ? GameWon(
              buttonKey: const Key('memory-again'),
              text: Text(s.movesWin(_moves),
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: ink)),
              button: s.playAgainBtn,
              onAgain: () => setState(_deal),
            )
          : Column(children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
                child: Row(children: [
                  Text(s.namesIn, style: const TextStyle(color: AppColors.muted, fontWeight: FontWeight.w700)),
                  const SizedBox(width: 12),
                  Expanded(
                    child: LangPicker(
                        value: _wordLang,
                        short: true,
                        keyPrefix: 'names',
                        onChanged: (l) => setState(() => _wordLang = l)),
                  ),
                ]),
              ),
              Expanded(
                // the 12 cards always fill the screen: no scrolling in the middle of a game
                child: LayoutBuilder(builder: (context, box) {
                  const pad = 14.0, gap = 10.0;
                  final w = (box.maxWidth - 2 * pad - 2 * gap) / 3, h = (box.maxHeight - 2 * pad - 3 * gap) / 4;
                  return GridView.count(
                    padding: const EdgeInsets.all(pad),
                    crossAxisCount: 3,
                    mainAxisSpacing: gap,
                    crossAxisSpacing: gap,
                    childAspectRatio: w / h.clamp(80.0, w * 1.35),
                    children: [for (var i = 0; i < _cards.length; i++) _cardView(_cards[i], i)],
                  );
                }),
              ),
            ]),
    );
  }

  Widget _cardView(_Card c, int i) {
    final showing = c.open || c.matched;
    return GestureDetector(
      key: Key('card-$i'),
      onTap: () => _tap(c),
      child: AnimatedSwitcher(
        duration: const Duration(milliseconds: 420),
        // a card flip: the old face turns away, the new one turns in
        transitionBuilder: (child, anim) {
          final rotate = Tween(begin: math.pi, end: 0.0).animate(anim);
          return AnimatedBuilder(
            animation: rotate,
            child: child,
            builder: (context, child) {
              final isOut = child!.key != ValueKey(showing);
              final angle = isOut ? math.min(rotate.value, math.pi / 2) : rotate.value;
              return Transform(
                alignment: Alignment.center,
                transform: Matrix4.identity()
                  ..setEntry(3, 2, 0.0015)
                  ..rotateY(angle),
                child: angle > math.pi / 2 ? const SizedBox.shrink() : child,
              );
            },
          );
        },
        layoutBuilder: (current, previous) =>
            Stack(fit: StackFit.expand, children: [...previous, if (current != null) current]),
        child: Container(
          key: ValueKey(showing),
          decoration: BoxDecoration(
            color: Colors.white,
            gradient: showing ? null : headerGradient(widget.progress.book.color),
            borderRadius: BorderRadius.circular(18),
            border: Border.all(
                color: c.matched ? const Color(0xFF22B07D) : (showing ? c.animal.color : Colors.white), width: 3),
            boxShadow: const [BoxShadow(color: Color(0x22000000), blurRadius: 6, offset: Offset(0, 3))],
          ),
          clipBehavior: Clip.antiAlias,
          child: !showing
              ? Center(
                  child: CircleAvatar(
                  radius: 30,
                  backgroundColor: Colors.white.withOpacity(0.22),
                  child: Icon(
                      switch (widget.progress.book.kind) {
                        'vehicles' => Icons.directions_car_rounded,
                        'letters' => Icons.abc_rounded,
                        'colors' => Icons.palette_rounded,
                        'heritage' => Icons.mosque_rounded,
                        'shapes' => Icons.category_rounded,
                        'numbers' => Icons.pin_rounded,
                        _ => Icons.pets_rounded,
                      },
                      color: Colors.white,
                      size: 36),
                ))
              : c.isPhoto
                  ? Image.asset(c.animal.thumbAsset, fit: BoxFit.cover)
                  : Center(
                      child: Padding(
                        padding: const EdgeInsets.all(6),
                        child: Text(c.animal.name(_wordLang),
                            textAlign: TextAlign.center,
                            style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: c.animal.color)),
                      ),
                    ),
        ),
      ),
    );
  }
}
