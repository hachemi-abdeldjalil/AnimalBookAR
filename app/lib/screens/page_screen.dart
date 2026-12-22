import 'package:flutter/material.dart';

import '../animals.dart';
import '../progress.dart';
import '../ui.dart';

/// Shows one book page full screen, so a second phone can scan it when there
/// is no printed book at hand. Nothing covers the page: it is a camera target.
class PageScreen extends StatelessWidget {
  const PageScreen({super.key, required this.animal, required this.progress});
  final Animal animal;
  final Progress progress;

  @override
  Widget build(BuildContext context) {
    final s = progress.s;
    return GameScaffold(
      title: animal.name(progress.lang),
      hint: s.page(animal.page),
      color: animal.color,
      child: Column(children: [
        Expanded(
          child: InteractiveViewer(
            maxScale: 4,
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: DecoratedBox(
                  decoration: const BoxDecoration(
                      boxShadow: [BoxShadow(color: Color(0x33000000), blurRadius: 18, offset: Offset(0, 8))]),
                  child: Image.asset(animal.pageAsset, fit: BoxFit.contain),
                ),
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(18, 0, 18, 16),
          child: AppCard(
            padding: const EdgeInsets.all(14),
            child: Row(children: [
              const Icon(Icons.phonelink_ring_rounded, color: AppColors.brandDark, size: 28),
              const SizedBox(width: 12),
              Expanded(
                  child: Text(s.showPageHint,
                      style: const TextStyle(color: AppColors.muted, fontSize: 13.5, height: 1.35))),
            ]),
          ),
        ),
      ]),
    );
  }
}
