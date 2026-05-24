from earlybird.news import classify_news_silence


def test_classify_news_silence_scores_quiet() -> None:
    status, score = classify_news_silence(pr_found=False, media_found=False, eightk_found=False)
    assert score == 15
    assert "no_pr" in status
    assert "no_8k" in status
    assert "no_media" in status


def test_classify_news_silence_unknowns() -> None:
    status, score = classify_news_silence(pr_found=None, media_found=None, eightk_found=None)
    assert score == 0
    assert "unknown" in status
