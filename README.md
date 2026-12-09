# 予約中の記事

このブランチに置いた記事は、front matter の `publish_at`（日本時間）を過ぎると、
main の `.github/workflows/publish-scheduled.yml` が main へ移して公開する（毎時7分に確認）。
公開した記事はこのブランチから消える。書き方は main の README の「予約投稿」を参照。
