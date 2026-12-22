// Pictures of every screen, without a phone (not run by `flutter test`):
//   SHOTS=/tmp/shots flutter test --update-goldens test/screen_shots.dart
// SHOT_LANG=ar|fr|en (default en). SHOT_SIZE=360x640 for a small phone.
import 'dart:convert';
import 'dart:io';

import 'package:animal_book_ar/books.dart';
import 'package:animal_book_ar/main.dart';
import 'package:animal_book_ar/progress.dart';
import 'package:animal_book_ar/screens/animal_sheet.dart';
import 'package:animal_book_ar/screens/credits_screen.dart';
import 'package:animal_book_ar/screens/home_screen.dart';
import 'package:animal_book_ar/screens/memory_game.dart';
import 'package:animal_book_ar/screens/mix_game.dart';
import 'package:animal_book_ar/screens/page_screen.dart';
import 'package:animal_book_ar/screens/parents_screen.dart';
import 'package:animal_book_ar/screens/profile_screen.dart';
import 'package:animal_book_ar/screens/sort_game.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _out = Platform.environment['SHOTS'] ?? '/tmp/shots';
final _size = Platform.environment['SHOT_SIZE']?.split('x').map(double.parse).toList();
final _lang = Platform.environment['SHOT_LANG'] ?? 'en';

void main() {
  setUpAll(() async {
    final manifest = json.decode(await rootBundle.loadString('FontManifest.json')) as List;
    for (final f in manifest) {
      final loader = FontLoader(f['family'] as String);
      for (final a in f['fonts'] as List) {
        loader.addFont(rootBundle.load(a['asset'] as String));
      }
      await loader.load();
    }
  });

  Future<Progress> child(WidgetTester t, {bool fresh = false}) async {
    SharedPreferences.setMockInitialValues(fresh
        ? {'lang': _lang}
        : {
            'lang': _lang,
            'name': _lang == 'ar' ? 'يحيى' : 'Yahia',
            'met': ['horse', 'fox', 'flamingo', 'parrot', 'stork', 'cow', 'car', 'taxi'],
          });
    return (await t.runAsync(() async => Progress.loadLibrary(await Book.loadAll())))!;
  }

  void shot(String name, Widget Function(BuildContext, Progress) screen,
      {bool fresh = false, String? book, double height = 860, bool app = false, bool sheet = false, List<String> taps = const []}) {
    testWidgets(name, (t) async {
      debugDisableShadows = false;
      t.view.devicePixelRatio = 1.5;
      t.view.physicalSize = (_size == null ? Size(400, height) : Size(_size![0], _size![1])) * 1.5;
      t.view.padding = const FakeViewPadding(top: 42);
      addTearDown(t.view.reset);
      final p = await child(t, fresh: fresh);
      if (book != null) p.openBook(book);
      await t.pumpWidget(AnimalBookApp(progress: p));
      if (!app) {
        final nav = t.state<NavigatorState>(find.byType(Navigator).first);
        if (sheet) {
          showModalBottomSheet<void>(
              context: nav.context,
              isScrollControlled: true,
              showDragHandle: true,
              backgroundColor: const Color(0xFFFFF8EF),
              builder: (c) => screen(c, p));
        } else {
          nav.push(MaterialPageRoute<void>(builder: (c) => screen(c, p)));
        }
      }
      await t.pump();
      for (final k in taps) {
        await t.pump(const Duration(seconds: 1));
        await t.tap(find.byKey(Key(k)));
      }
      for (var i = 0; i < 4; i++) {
        await t.pump(const Duration(milliseconds: 500));
        await t.runAsync(() async {
          for (final e in find.byType(Image).evaluate()) {
            await precacheImage((e.widget as Image).image, e, onError: (_, __) {});
          }
        });
      }
      await t.pump(const Duration(milliseconds: 500));
      await expectLater(find.byType(MaterialApp), matchesGoldenFile(Uri.file('$_out/$name.png')));
      await t.pumpWidget(const SizedBox());
      await t.pump(const Duration(seconds: 5));
      debugDisableShadows = true;
    });
  }

  shot('01_welcome', (_, __) => const SizedBox(), fresh: true, app: true);
  shot('02_books', (_, __) => const SizedBox(), app: true, height: 1500);
  shot('03_map', (_, p) => HomeScreen(progress: p), book: 'animals', height: 1300);
  shot('04_sheet', (_, p) => AnimalSheet(animal: p.animals.first, progress: p, onScan: ({quiz = false}) {}),
      book: 'animals', sheet: true);
  shot('05_page', (_, p) => PageScreen(animal: p.animals.first, progress: p), book: 'animals');
  shot('06_profile', (_, p) => ProfileScreen(progress: p), height: 1900);
  shot('07_parents', (_, p) => ParentsScreen(progress: p, cloud: null), height: 1900);
  shot('08_credits', (_, p) => CreditsScreen(s: p.s));
  shot('09_memory', (_, p) => MemoryGame(progress: p), book: 'animals', taps: ['card-0']);
  shot('10_sort', (_, p) => SortGame(progress: p), book: 'animals');
  shot('11_mix', (_, p) => MixGame(progress: p), book: 'colors', taps: ['pot-blue', 'pot-yellow']);
}
