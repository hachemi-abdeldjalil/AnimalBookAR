import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';

import '../l10n.dart';
import '../ui.dart';

/// Who made the photos, sounds and 3D models (assets/credits.md, written by
/// tool/make_credits.py). The CC BY / BY-SA licences ask for this to be shown.
class CreditsScreen extends StatelessWidget {
  const CreditsScreen({super.key, required this.s});
  final S s;

  static final _link = RegExp(r'\[([^\]]*)\]\(([^)]*)\)');

  static List<(String?, List<String>)> parse(String md) {
    final out = <(String?, List<String>)>[];
    for (final line in md.split('\n')) {
      if (line.startsWith('## ')) {
        out.add((line.substring(3).trim(), const []));
      } else if (line.startsWith('|') && !line.startsWith('|---') && !line.startsWith('| Item ')) {
        final cells = line.split('|').map((c) => c.trim()).toList();
        if (cells.length < 3) continue;
        out.add(
            (null, cells.sublist(1, cells.length - 1).map((c) => c.replaceAllMapped(_link, (m) => m[2]!)).toList()));
      }
    }
    return out;
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.ltr,
      child: Scaffold(
        backgroundColor: AppColors.cream,
        appBar: AppBar(
          title: Text(s.credits, style: const TextStyle(fontWeight: FontWeight.w800)),
          backgroundColor: AppColors.cream,
          surfaceTintColor: Colors.transparent,
        ),
        body: FutureBuilder<String>(
          future: rootBundle.loadString('assets/credits.md'),
          builder: (context, snap) {
            if (!snap.hasData) return const Center(child: CircularProgressIndicator());
            final rows = parse(snap.data!);
            return ListView.builder(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 32),
              itemCount: rows.length,
              itemBuilder: (context, i) {
                final (head, cells) = rows[i];
                if (head != null) return SectionLabel(head);
                final url = cells.skip(1).where((c) => c.startsWith('http')).firstOrNull;
                final rest = [
                  for (final c in cells.skip(1))
                    if (c.isNotEmpty) c.startsWith('http') ? Uri.parse(c).host.replaceFirst('www.', '') : c
                ].join(' \u00b7 ');
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: AppCard(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                    onTap: url == null ? null : () => InAppBrowser.openWithSystemBrowser(url: WebUri(url)),
                    child: Row(children: [
                      Expanded(
                        child: Text.rich(TextSpan(children: [
                          TextSpan(
                              text: '${cells.first}\n',
                              style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.ink, fontSize: 14)),
                          TextSpan(
                              text: rest, style: const TextStyle(color: AppColors.muted, fontSize: 12, height: 1.35)),
                        ])),
                      ),
                      if (url != null) const Icon(Icons.open_in_new_rounded, size: 18, color: AppColors.muted),
                    ]),
                  ),
                );
              },
            );
          },
        ),
      ),
    );
  }
}
