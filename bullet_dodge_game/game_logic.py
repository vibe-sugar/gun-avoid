"""
파일명: game_logic.py
목적: 총알 피하기 게임의 핵심 게임 루프, 난이도 조절, 점수 계산, HUD 렌더링 담당
작성일: 2026-05-10
버전: 1.0.0
"""

import math
import pygame
from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    BULLET_INITIAL_SPEED, BULLET_MAX_SPEED,
    BULLET_SPEED_RAMP_START, BULLET_SPEED_RAMP_END,
    SPAWN_INTERVAL_INITIAL, SPAWN_INTERVAL_MIN,
    SPAWN_COUNT_INITIAL, SPAWN_COUNT_MAX,
    DIFFICULTY_STAGES,
    COLOR_BG, COLOR_SCORE, COLOR_HUD, COLOR_WARNING,
    COLOR_GRID, COLOR_DEAD, COLOR_TITLE, COLOR_SUBTITLE,
)
from game_objects import Player, Bullet


# ══════════════════════════════════════════════════
# 유틸리티 함수
# ══════════════════════════════════════════════════

def lerp(a: float, b: float, t: float) -> float:
    """
    선형 보간(Linear Interpolation) 함수.
    Args:
        a: 시작값
        b: 끝값
        t: 보간 비율 (0.0 ~ 1.0)
    Returns:
        float: 보간된 값
    """
    return a + (b - a) * max(0.0, min(1.0, t))


def get_difficulty_label(elapsed: float) -> tuple[str, tuple]:
    """
    경과 시간에 따라 현재 난이도 레이블과 색상을 반환한다.
    Args:
        elapsed: 경과 시간(초)
    Returns:
        tuple[str, tuple]: (레이블 문자열, RGB 색상)
    """
    label, color = DIFFICULTY_STAGES[0][1], DIFFICULTY_STAGES[0][2]
    for threshold, lbl, col in DIFFICULTY_STAGES:
        if elapsed >= threshold:
            label, color = lbl, col
    return label, color


def calc_bullet_speed(elapsed: float) -> float:
    """
    경과 시간에 따라 총알 속도를 선형 보간으로 계산한다.
    Args:
        elapsed: 경과 시간(초)
    Returns:
        float: 현재 총알 속도
    """
    t = (elapsed - BULLET_SPEED_RAMP_START) / max(
        1, BULLET_SPEED_RAMP_END - BULLET_SPEED_RAMP_START
    )
    return lerp(BULLET_INITIAL_SPEED, BULLET_MAX_SPEED, t)


def calc_spawn_interval(elapsed: float) -> int:
    """
    경과 시간에 따라 총알 스폰 간격(프레임)을 계산한다.
    시간이 지날수록 간격이 짧아진다 (더 자주 스폰).
    Args:
        elapsed: 경과 시간(초)
    Returns:
        int: 스폰 간격(프레임)
    """
    t = (elapsed - BULLET_SPEED_RAMP_START) / max(
        1, BULLET_SPEED_RAMP_END - BULLET_SPEED_RAMP_START
    )
    return int(lerp(SPAWN_INTERVAL_INITIAL, SPAWN_INTERVAL_MIN, t))


def calc_spawn_count(elapsed: float) -> int:
    """
    경과 시간에 따라 한 번에 스폰할 총알 수를 계산한다.
    Args:
        elapsed: 경과 시간(초)
    Returns:
        int: 동시 스폰 총알 수
    """
    t = (elapsed - BULLET_SPEED_RAMP_START) / max(
        1, BULLET_SPEED_RAMP_END - BULLET_SPEED_RAMP_START
    )
    return int(lerp(SPAWN_COUNT_INITIAL, SPAWN_COUNT_MAX, t))


# ══════════════════════════════════════════════════
# 렌더링 헬퍼 함수
# ══════════════════════════════════════════════════

def draw_grid(surface: pygame.Surface) -> None:
    """
    배경에 격자 무늬를 그린다 (사이버 느낌 연출).
    Args:
        surface: 렌더링 대상 Surface
    """
    step = 40
    for x in range(0, SCREEN_WIDTH, step):
        pygame.draw.line(surface, COLOR_GRID, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, step):
        pygame.draw.line(surface, COLOR_GRID, (0, y), (SCREEN_WIDTH, y))


def draw_hud(
    surface: pygame.Surface,
    font_large: pygame.font.Font,
    font_medium: pygame.font.Font,
    font_small: pygame.font.Font,
    score: int,
    elapsed: float,
    bullet_count: int,
) -> None:
    """
    HUD(Heads-Up Display)를 화면에 렌더링한다.
    - 우측 하단: 점수
    - 좌측 상단: 생존 시간, 총알 수
    - 우측 상단: 난이도 레이블
    Args:
        surface      : 렌더링 대상 Surface
        font_large   : 점수 출력용 큰 폰트
        font_medium  : 중간 크기 폰트
        font_small   : 보조 정보용 작은 폰트
        score        : 현재 점수
        elapsed      : 경과 시간(초)
        bullet_count : 현재 활성 총알 수
    """
    pad = 12  # 여백

    # ── 난이도 레이블 (우측 상단) ──────────────
    diff_label, diff_color = get_difficulty_label(elapsed)
    diff_surf = font_medium.render(f"[ {diff_label} ]", True, diff_color)
    surface.blit(diff_surf, (SCREEN_WIDTH - diff_surf.get_width() - pad, pad))

    # ── 생존 시간 (좌측 상단) ──────────────────
    time_text  = font_small.render(f"TIME  {elapsed:.1f}s", True, COLOR_HUD)
    surface.blit(time_text, (pad, pad))

    # ── 현재 화면 내 총알 수 (좌측 상단 아래) ──
    bullet_text = font_small.render(f"BULLETS  {bullet_count}", True, COLOR_HUD)
    surface.blit(bullet_text, (pad, pad + time_text.get_height() + 4))

    # ── 점수 (우측 하단) ───────────────────────
    score_str  = f"{score:,}"
    score_surf = font_large.render(score_str, True, COLOR_SCORE)
    label_surf = font_small.render("SCORE", True, (180, 180, 200))

    score_x = SCREEN_WIDTH  - score_surf.get_width()  - pad
    score_y = SCREEN_HEIGHT - score_surf.get_height() - pad
    label_x = SCREEN_WIDTH  - label_surf.get_width()  - pad
    label_y = score_y - label_surf.get_height() - 2

    # 점수 배경 패널
    panel_w = max(score_surf.get_width(), label_surf.get_width()) + pad * 2
    panel_h = score_surf.get_height() + label_surf.get_height() + pad * 2 + 2
    panel_x = SCREEN_WIDTH - panel_w - pad // 2
    panel_y = SCREEN_HEIGHT - panel_h - pad // 2

    panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (0, 0, 0, 140), (0, 0, panel_w, panel_h), border_radius=8)
    pygame.draw.rect(panel_surf, (80, 80, 120, 100), (0, 0, panel_w, panel_h),
                     width=1, border_radius=8)
    surface.blit(panel_surf, (panel_x, panel_y))

    surface.blit(label_surf, (label_x, label_y))
    surface.blit(score_surf, (score_x, score_y))


def draw_death_screen(
    surface: pygame.Surface,
    font_title: pygame.font.Font,
    font_medium: pygame.font.Font,
    font_small: pygame.font.Font,
    score: int,
    elapsed: float,
    best_score: int,
    alpha: int,
) -> None:
    """
    사망 화면(게임 오버) 오버레이를 렌더링한다.
    Args:
        surface    : 렌더링 대상 Surface
        font_title : 타이틀 폰트
        font_medium: 중간 폰트
        font_small : 작은 폰트
        score      : 최종 점수
        elapsed    : 생존 시간(초)
        best_score : 최고 점수
        alpha      : 오버레이 투명도 (0~255, 페이드인 효과)
    """
    # 반투명 어두운 오버레이
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, min(alpha, 180)))
    surface.blit(overlay, (0, 0))

    if alpha < 30:
        return  # 페이드인 초반엔 텍스트 숨김

    cx = SCREEN_WIDTH  // 2
    cy = SCREEN_HEIGHT // 2

    def blit_center(surf, y_offset):
        """중앙 정렬로 surface를 그린다."""
        surface.blit(surf, (cx - surf.get_width() // 2, cy + y_offset))

    # GAME OVER 타이틀
    go_surf = font_title.render("GAME OVER", True, COLOR_DEAD)
    blit_center(go_surf, -130)

    # 구분선
    pygame.draw.line(surface, (100, 100, 120),
                     (cx - 160, cy - 60), (cx + 160, cy - 60), 1)

    # 점수
    score_surf = font_medium.render(f"SCORE  {score:,}", True, COLOR_SCORE)
    blit_center(score_surf, -50)

    # 생존 시간
    time_surf = font_small.render(f"생존 시간  {elapsed:.2f}초", True, COLOR_HUD)
    blit_center(time_surf, 5)

    # 최고 점수
    best_color = (255, 220, 50) if score >= best_score else (160, 160, 180)
    best_text  = "🏆 NEW BEST!" if score >= best_score else f"BEST  {best_score:,}"
    best_surf  = font_small.render(best_text, True, best_color)
    blit_center(best_surf, 40)

    # 재시작 안내
    restart_surf = font_small.render("[ R ] 재시작    [ ESC ] 종료", True, (140, 180, 220))
    blit_center(restart_surf, 100)


def draw_start_screen(
    surface: pygame.Surface,
    font_title: pygame.font.Font,
    font_medium: pygame.font.Font,
    font_small: pygame.font.Font,
    tick: int,
) -> None:
    """
    게임 시작 화면을 렌더링한다.
    Args:
        surface    : 렌더링 대상 Surface
        font_title : 타이틀 폰트
        font_medium: 중간 폰트
        font_small : 작은 폰트
        tick       : 현재 프레임 카운터 (애니메이션용)
    """
    cx = SCREEN_WIDTH  // 2
    cy = SCREEN_HEIGHT // 2

    def blit_center(surf, y_offset):
        surface.blit(surf, (cx - surf.get_width() // 2, cy + y_offset))

    # 타이틀
    title_surf = font_title.render("BULLET  DODGE", True, COLOR_TITLE)
    blit_center(title_surf, -140)

    # 서브타이틀 (물결 애니메이션)
    sub_surf = font_medium.render("총알을 피하라!", True, COLOR_SUBTITLE)
    blit_center(sub_surf, -60)

    # 조작 방법
    lines = [
        "이동 : WASD / 방향키",
        "총알을 피해 최대한 오래 생존하세요.",
        "시간이 지날수록 총알이 빨라집니다!",
    ]
    for i, line in enumerate(lines):
        s = font_small.render(line, True, COLOR_HUD)
        blit_center(s, 20 + i * 28)

    # 깜빡이는 시작 안내 (30프레임 주기)
    if (tick // 30) % 2 == 0:
        start_surf = font_medium.render("SPACE 또는 ENTER 로 시작", True, (255, 255, 255))
        blit_center(start_surf, 130)
