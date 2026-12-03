"""
파일명: main.py
목적: 총알 피하기 게임 진입점 - pygame 초기화, 게임 상태 관리, 메인 루프 실행
작성일: 2026-05-10
버전: 1.0.0
"""

import sys
import pygame

from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE,
    COLOR_BG,
)
from game_objects import Player, Bullet
from game_logic import (
    draw_grid, draw_hud, draw_death_screen, draw_start_screen,
    calc_bullet_speed, calc_spawn_interval, calc_spawn_count,
)
from logger import setup_logger, log_session_start, log_session_end


# ══════════════════════════════════════════════════
# 상태 상수
# ══════════════════════════════════════════════════
STATE_START  = "start"   # 시작 화면
STATE_PLAY   = "play"    # 게임 플레이 중
STATE_DEAD   = "dead"    # 게임 오버 화면


# ══════════════════════════════════════════════════
# 폰트 로드 헬퍼
# ══════════════════════════════════════════════════

def load_fonts() -> dict:
    """
    시스템 폰트를 로드한다. 한글을 지원하는 폰트를 우선 시도하고,
    없을 경우 pygame 기본 폰트로 폴백한다.
    Returns:
        dict: 키(large/medium/small/title) → pygame.font.Font
    """
    # 한글 지원 폰트 후보 (Windows / Linux / macOS 순)
    korean_candidates = [
        "malgun gothic", "맑은 고딕",
        "nanum gothic", "nanumgothic",
        "gulim", "dotum",
        "AppleGothic", "Apple SD Gothic Neo",
        "NotoSansCJK", "UnDotum",
    ]

    def get_font(size: int) -> pygame.font.Font:
        for name in korean_candidates:
            try:
                font = pygame.font.SysFont(name, size)
                # 간단한 한글 렌더 테스트
                font.render("테스트", True, (255, 255, 255))
                return font
            except Exception:
                continue
        # 폴백: pygame 기본 폰트
        return pygame.font.Font(None, size)

    return {
        "title" : get_font(72),
        "large" : get_font(52),
        "medium": get_font(32),
        "small" : get_font(24),
    }


# ══════════════════════════════════════════════════
# GameSession 클래스
# ══════════════════════════════════════════════════

class GameSession:
    """
    단일 게임 세션의 상태를 관리한다.
    - 플레이어, 총알 목록, 점수, 경과 시간 등을 보관
    - 매 재시작 시 reset() 으로 초기화
    """

    def __init__(self):
        """게임 세션을 초기 상태로 설정한다."""
        self.player         = Player()
        self.bullets: list[Bullet] = []
        self.score          = 0
        self.elapsed        = 0.0   # 생존 시간(초)
        self.frame_count    = 0     # 총 경과 프레임
        self.spawn_timer    = 0     # 다음 스폰까지 남은 프레임

    def reset(self) -> None:
        """세션을 초기 상태로 리셋한다 (재시작용)."""
        self.player.reset()
        self.bullets.clear()
        self.score       = 0
        self.elapsed     = 0.0
        self.frame_count = 0
        self.spawn_timer = 0

    def update(self, keys) -> bool:
        """
        매 프레임 게임 상태를 갱신한다.
        Args:
            keys: pygame.key.get_pressed() 반환값
        Returns:
            bool: True = 계속 진행, False = 플레이어 사망
        """
        self.frame_count += 1
        self.elapsed      = self.frame_count / FPS

        # 점수 증가: 프레임당 1점 + 시간 보너스 배율
        time_multiplier = max(1, int(self.elapsed / 5))
        self.score += time_multiplier

        # 플레이어 이동 업데이트
        self.player.update(keys)

        # ── 총알 스폰 ──────────────────────────
        self.spawn_timer -= 1
        if self.spawn_timer <= 0:
            interval = calc_spawn_interval(self.elapsed)
            count    = calc_spawn_count(self.elapsed)
            speed    = calc_bullet_speed(self.elapsed)

            for _ in range(count):
                self.bullets.append(
                    Bullet(self.player.x, self.player.y, speed)
                )
            self.spawn_timer = interval

        # ── 총알 업데이트 및 충돌 검사 ─────────
        next_bullets = []
        for bullet in self.bullets:
            bullet.update()
            if not bullet.active:
                continue  # 화면 밖으로 나간 총알 제거
            if self.player.collides_with(bullet):
                return False   # 충돌 → 사망
            next_bullets.append(bullet)

        self.bullets = next_bullets
        return True  # 생존 중


# ══════════════════════════════════════════════════
# 메인 함수
# ══════════════════════════════════════════════════

def main() -> None:
    """
    게임의 진입점.
    pygame 초기화 → 창 생성 → 게임 루프 실행 → 정리 순서로 동작한다.
    """
    # ── 로거 초기화 ───────────────────────────
    logger = setup_logger()
    log_session_start(logger)
    logger.info("pygame 초기화 시작")

    try:
        pygame.init()
        pygame.display.set_caption(TITLE)
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        clock  = pygame.time.Clock()

        # 폰트 로드
        fonts   = load_fonts()
        logger.info("폰트 로드 완료")

        # 게임 세션 및 전역 상태
        session    = GameSession()
        state      = STATE_START
        best_score = 0
        tick       = 0          # 시작 화면 애니메이션 카운터
        death_alpha = 0         # 사망 화면 페이드인 값
        last_score  = 0         # 직전 세션 점수
        last_elapsed = 0.0

        logger.info("게임 루프 시작")

        # ══════════════════════════════════════
        # 메인 게임 루프
        # ══════════════════════════════════════
        running = True
        while running:
            clock.tick(FPS)
            tick += 1

            # ── 이벤트 처리 ───────────────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    # ESC: 항상 종료
                    if event.key == pygame.K_ESCAPE:
                        running = False

                    # 시작 화면 → SPACE / ENTER 로 게임 시작
                    elif state == STATE_START:
                        if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            session.reset()
                            state = STATE_PLAY
                            logger.info("게임 플레이 시작")

                    # 사망 화면 → R 로 재시작
                    elif state == STATE_DEAD:
                        if event.key == pygame.K_r:
                            session.reset()
                            state       = STATE_PLAY
                            death_alpha = 0
                            logger.info("게임 재시작")

            # ── 배경 그리기 ───────────────────
            screen.fill(COLOR_BG)
            draw_grid(screen)

            # ══════════════════════════════════
            # 상태별 처리
            # ══════════════════════════════════
            if state == STATE_START:
                # 시작 화면 렌더링
                draw_start_screen(
                    screen,
                    fonts["title"], fonts["medium"], fonts["small"],
                    tick,
                )

            elif state == STATE_PLAY:
                keys   = pygame.key.get_pressed()
                alive  = session.update(keys)

                # 총알 렌더링
                for bullet in session.bullets:
                    bullet.draw(screen)

                # 플레이어 렌더링
                session.player.draw(screen)

                # HUD 렌더링
                draw_hud(
                    screen,
                    fonts["large"], fonts["medium"], fonts["small"],
                    session.score,
                    session.elapsed,
                    len(session.bullets),
                )

                # 사망 처리
                if not alive:
                    last_score   = session.score
                    last_elapsed = session.elapsed
                    if session.score > best_score:
                        best_score = session.score
                        logger.info(f"최고 점수 갱신! → {best_score:,}점")
                    state       = STATE_DEAD
                    death_alpha = 0
                    logger.info(
                        f"플레이어 사망 | 점수={last_score:,} | 생존={last_elapsed:.2f}s"
                    )
                    log_session_end(logger, last_score, last_elapsed)

            elif state == STATE_DEAD:
                # 직전 프레임 게임 화면(총알/플레이어)도 유지해 보여주기
                for bullet in session.bullets:
                    bullet.draw(screen)
                session.player.draw(screen)

                # 페이드인 증가
                death_alpha = min(255, death_alpha + 6)

                draw_death_screen(
                    screen,
                    fonts["title"], fonts["medium"], fonts["small"],
                    last_score, last_elapsed, best_score,
                    death_alpha,
                )

            pygame.display.flip()

        # ── 정상 종료 처리 ────────────────────
        logger.info(f"게임 정상 종료 | 최고 점수: {best_score:,}점")

    except Exception as e:
        # 예외 발생 시 로그에 기록하고 콘솔에도 출력
        logger.exception(f"예기치 않은 오류 발생: {e}")
        print(f"\n[오류] {e}")
        sys.exit(1)

    finally:
        pygame.quit()
        logger.info("pygame 종료 완료")


# ══════════════════════════════════════════════════
if __name__ == "__main__":
    main()
