import 'dart:math';

import 'package:flutter/material.dart';

import '../animals.dart';
import '../l10n.dart';
import '../progress.dart';
import '../speech.dart';
import '../ui.dart';

/// Sort the animals (no camera): an animal appears, the child picks where it
/// lives (farm, pet, wild) or what it eats (plants, meat, everything).
/// Ten questions, a mix of both kinds; finishing gives a star.
class SortGame extends StatefulWidget {
  const SortGame({super.key, required this.progress});
  final Progress progress;

  @override
  State<SortGame> createState() => _SortGameState();
}

class _Question {
  const _Question(this.animal, this.byDiet);
  final Animal animal;
  final bool byDiet; // what it eats (else: farm / pet / wild)
  String get answer => byDiet ? animal.diet! : animal.group!;
  List<String> get choices => byDiet ? const ['herbivore', 'carnivore', 'omnivore'] : const ['farm', 'pet', 'wild'];
}

class _SortGameState extends State<SortGame> {
  static const rounds = 10;
  final _rnd = Random();
  late List<_Question> _qs;
  int _i = 0;
  int _right = 0;
  String? _picked; // the last choice, while it shows right / wrong
  bool _missed = false; // a wrong try on this question

  @override
  void initState() {
    super.initState();
    _deal();
  }

  void _deal() {
    final animals = widget.progress.animals.where((a) => a.group != null && a.diet != null).toList()..shuffle(_rnd);
    _qs = [for (var k = 0; k < rounds; k++) _Question(animals[k % animals.length], k.isOdd)];
    _i = 0;
    _right = 0;
    _picked = null;
    _missed = false;
  }

  void _choose(String c) {
    if (_picked != null && _picked == _qs[_i].answer) return; // waiting for the next one
    final q = _qs[_i];
    final s = widget.progress.s;
    final lang = widget.progress.lang;
    setState(() => _picked = c);
    if (c == q.answer) {
      if (!_missed) _right++;
      Speech.instance.say(s.sortRight(q.animal.name(lang), s.category(c)), lang);
      Future.delayed(const Duration(milliseconds: 1500), () {
        if (!mounted) return;
        setState(() {
          _i++;
          _picked = null;
          _missed = false;
        });
        if (_i == rounds) widget.progress.markMemoryWin(); // a game won: a star
      });
    } else {
      _missed = true;
      Speech.instance.say(s.sortWrong, lang);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.progress.s;
    final lang = widget.progress.lang;
    final done = _i >= rounds;
    return GameScaffold(
      title: s.sortGame,
      hint: s.sortHint,
      color: AppColors.green,
      badge: '${done ? rounds : _i + 1} / $rounds',
      header: ProgressBar(value: _i / rounds, color: Colors.white, track: Colors.white.withOpacity(0.3)),
      child: done
          ? GameWon(
              text: Text(s.sortDone(_right, rounds),
                  key: const Key('sort-done'),
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800, color: AppColors.ink)),
              button: s.playAgainBtn,
              onAgain: () => setState(_deal),
            )
          : _question(context, _qs[_i], s, lang),
    );
  }

  Widget _question(BuildContext context, _Question q, S s, Lang lang) {
    final a = q.animal;
    return Padding(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 18),
      child: Column(children: [
        // the animal's stage: its picture as big as the screen allows
        Expanded(
          child: FadeSlideIn(
            key: ValueKey(_i),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(28),
                gradient: const LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [Color(0xFFDDF3FA), Color(0xFFC3E8CF)],
                ),
              ),
              child: Column(children: [
                Expanded(
                  child: LayoutBuilder(
                    builder: (context, box) => Center(
                        child: StickerSpot(a.stickerAsset, fallback: a.thumbAsset, size: box.biggest.shortestSide)),
                  ),
                ),
                const SizedBox(height: 8),
                Text(a.name(lang),
                    style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: AppColors.ink)),
              ]),
            ),
          ),
        ),
        const SizedBox(height: 16),
        Text(q.byDiet ? s.sortEats : s.sortWhere,
            key: const Key('sort-question'),
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppColors.ink)),
        const SizedBox(height: 14),
        // three big tiles side by side: every choice is under a thumb
        IntrinsicHeight(
          child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            for (final (i, c) in q.choices.indexed) ...[
              if (i > 0) const SizedBox(width: 10),
              Expanded(child: _choice(q, c, s)),
            ],
          ]),
        ),
      ]),
    );
  }

  Widget _choice(_Question q, String c, S s) {
    final picked = _picked == c, right = c == q.answer;
    final color = _color(c);
    return Pressable(
      key: Key('sort-$c'),
      onTap: () => _choose(c),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        constraints: const BoxConstraints(minHeight: 124),
        padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 6),
        decoration: BoxDecoration(
          color: picked ? (right ? const Color(0xFF15795A) : const Color(0xFFC93A2E)) : Colors.white,
          borderRadius: BorderRadius.circular(22),
          border: Border.all(color: picked ? Colors.transparent : color.withOpacity(0.45), width: 2),
          boxShadow: [BoxShadow(color: color.withOpacity(0.18), blurRadius: 12, offset: const Offset(0, 5))],
        ),
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          CircleAvatar(
            radius: 26,
            backgroundColor: picked ? Colors.white : color.withOpacity(0.15),
            child: Icon(picked ? (right ? Icons.check_rounded : Icons.close_rounded) : _icon(c),
                color: picked ? (right ? const Color(0xFF15795A) : const Color(0xFFC93A2E)) : color, size: 30),
          ),
          const SizedBox(height: 10),
          // two lines, shrunk if needed: never a word cut in two
          FittedBox(
              fit: BoxFit.scaleDown,
              child: Text(s.category(c).replaceFirst(' ', '\n'),
                  textAlign: TextAlign.center,
                  style: TextStyle(
                      fontSize: 14,
                      height: 1.15,
                      fontWeight: FontWeight.w800,
                      color: picked ? Colors.white : AppColors.ink))),
        ]),
      ),
    );
  }

  Color _color(String c) => switch (c) {
        'farm' || 'omnivore' => AppColors.brandDark,
        'pet' || 'carnivore' => AppColors.berry,
        _ => const Color(0xFF178A62),
      };

  IconData _icon(String c) => switch (c) {
        'farm' => Icons.agriculture_rounded,
        'pet' => Icons.home_rounded,
        'wild' => Icons.forest_rounded,
        'herbivore' => Icons.eco_rounded,
        'carnivore' => Icons.set_meal_rounded,
        _ => Icons.restaurant_rounded,
      };
}
