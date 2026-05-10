"""
파일명: logger.py
목적: 게임 실행 로그를 콘솔 및 log.txt 파일에 동시 기록하는 로거 모듈
작성일: 2026-05-10
버전: 1.0.0
"""

import logging
import os
from datetime import datetime

# 로그 파일 경로 (실행 파일 기준 디렉토리)
LOG_FILE = "log.txt"


def setup_logger() -> logging.Logger:
    """
    게임 전용 로거를 초기화하여 반환한다.
    - 파일 핸들러 : log.txt 에 append 모드로 기록
    - 스트림 핸들러: 콘솔(stdout)에 동시 출력
    Returns:
        logging.Logger: 설정된 로거 인스턴스
    """
    logger = logging.getLogger("BulletDodge")
    logger.setLevel(logging.DEBUG)

    # 중복 핸들러 방지
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # ── 파일 핸들러 ──────────────────────────
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8", mode="a")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # ── 콘솔 핸들러 ──────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    return logger


def log_session_start(logger: logging.Logger) -> None:
    """세션 시작 구분선 및 타임스탬프를 로그에 기록한다."""
    border = "=" * 60
    logger.info(border)
    logger.info(f"  총알 피하기 게임 시작  [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
    logger.info(border)


def log_session_end(logger: logging.Logger, score: int, elapsed: float) -> None:
    """
    세션 종료 시 최종 결과를 로그에 기록한다.
    Args:
        logger  : 로거 인스턴스
        score   : 최종 점수
        elapsed : 생존 시간(초)
    """
    border = "-" * 60
    logger.info(border)
    logger.info(f"  게임 종료 | 점수: {score:,}점 | 생존 시간: {elapsed:.2f}초")
    logger.info(border)
