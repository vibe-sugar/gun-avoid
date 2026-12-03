"""
파일명: game_objects.py
목적: 플레이어 및 총알 게임 오브젝트 클래스 정의
작성일: 2026-05-10
버전: 1.0.0
"""

import math
import random
import pygame
from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    PLAYER_RADIUS, PLAYER_SPEED, PLAYER_HITBOX,
    BULLET_RADIUS,
    COLOR_PLAYER, COLOR_PLAYER_GLOW,
    COLOR_BULLET, COLOR_BULLET_CORE,
)


class Player:
    """
    플레이어 오브젝트.
    - 화면 중앙에서 시작
    - WASD / 방향키로 이동
    - 화면 경계 내에서만 움직임
    """

    def __init__(self):
        """플레이어를 화면 중앙에 초기화한다."""
        self.x = SCREEN_WIDTH  / 2
        self.y = SCREEN_HEIGHT / 2
        self.radius     = PLAYER_RADIUS
        self.hitbox     = PLAYER_HITBOX
        self.speed      = PLAYER_SPEED
        self.alive      = True
        # 이동 잔상(trail) 효과용 위치 기록
        self.trail: list[tuple[float, float]] = []
        self.trail_max  = 8

    # ──────────────────────────────────────────────
    # 업데이트
    # ──────────────────────────────────────────────
    def update(self, keys) -> None:
        """
        키 입력을 받아 플레이어를 이동시키고 화면 경계를 클램핑한다.
        Args:
            keys: pygame.key.get_pressed() 반환값
        """
        dx = dy = 0

        # WASD 및 방향키 모두 지원
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1

        # 대각선 이동 시 속도 정규화
        if dx != 0 and dy != 0:
            norm = math.sqrt(2)
            dx /= norm
            dy /= norm

        # 잔상 기록 (이전 위치 저장)
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.trail_max:
            self.trail.pop(0)

        # 위치 갱신 및 경계 처리
        self.x = max(self.radius, min(SCREEN_WIDTH  - self.radius, self.x + dx * self.speed))
        self.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.y + dy * self.speed))

    # ──────────────────────────────────────────────
    # 렌더링
    # ──────────────────────────────────────────────
    def draw(self, surface: pygame.Surface) -> None:
        """
        플레이어와 잔상 효과를 화면에 그린다.
        Args:
            surface: 렌더링 대상 pygame.Surface
        """
        # 잔상 효과
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(180 * (i + 1) / len(self.trail)) if self.trail else 0
            glow_r = max(2, self.radius - (len(self.trail) - i))
            trail_surf = pygame.Surface((glow_r * 2 + 4, glow_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (*COLOR_PLAYER_GLOW, alpha),
                               (glow_r + 2, glow_r + 2), glow_r)
            surface.blit(trail_surf, (int(tx) - glow_r - 2, int(ty) - glow_r - 2))

        # 외곽 발광 (glow)
        glow_surf = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*COLOR_PLAYER_GLOW, 80),
                           (self.radius * 2, self.radius * 2), self.radius + 6)
        surface.blit(glow_surf,
                     (int(self.x) - self.radius * 2, int(self.y) - self.radius * 2))

        # 플레이어 본체
        pygame.draw.circle(surface, COLOR_PLAYER,
                           (int(self.x), int(self.y)), self.radius)

        # 하이라이트 (빛 반사)
        pygame.draw.circle(surface, (200, 240, 255),
                           (int(self.x) - 4, int(self.y) - 4), 4)

    # ──────────────────────────────────────────────
    # 충돌 감지
    # ──────────────────────────────────────────────
    def collides_with(self, bullet: "Bullet") -> bool:
        """
        총알과의 충돌 여부를 원형 히트박스로 판정한다.
        Args:
            bullet: 충돌 검사할 Bullet 인스턴스
        Returns:
            bool: 충돌 여부
        """
        dx = self.x - bullet.x
        dy = self.y - bullet.y
        dist = math.sqrt(dx * dx + dy * dy)
        return dist < (self.hitbox + bullet.radius)

    def reset(self) -> None:
        """플레이어를 초기 상태(화면 중앙)로 리셋한다."""
        self.x     = SCREEN_WIDTH  / 2
        self.y     = SCREEN_HEIGHT / 2
        self.alive = True
        self.trail.clear()


# ══════════════════════════════════════════════════
class Bullet:
    """
    총알 오브젝트.
    - 화면 4방향(상/하/좌/우) 가장자리에서 스폰
    - 플레이어를 향해 직선으로 날아옴
    - 화면 밖으로 나가면 비활성화
    """

    def __init__(self, player_x: float, player_y: float, speed: float):
        """
        총알을 화면 가장자리 랜덤 위치에서 생성하고 플레이어 방향으로 조준한다.
        Args:
            player_x: 플레이어 현재 x 좌표
            player_y: 플레이어 현재 y 좌표
            speed   : 총알 이동 속도
        """
        self.radius = BULLET_RADIUS
        self.speed  = speed
        self.active = True

        # ── 스폰 위치 결정 (화면 4면 중 랜덤) ──
        side = random.randint(0, 3)
        margin = self.radius + 2

        if side == 0:   # 위
            self.x = random.uniform(margin, SCREEN_WIDTH  - margin)
            self.y = -margin
        elif side == 1: # 아래
            self.x = random.uniform(margin, SCREEN_WIDTH  - margin)
            self.y = SCREEN_HEIGHT + margin
        elif side == 2: # 왼쪽
            self.x = -margin
            self.y = random.uniform(margin, SCREEN_HEIGHT - margin)
        else:           # 오른쪽
            self.x = SCREEN_WIDTH + margin
            self.y = random.uniform(margin, SCREEN_HEIGHT - margin)

        # ── 플레이어를 향한 방향 벡터 계산 ──
        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist == 0:
            dist = 1  # 0 나누기 방지
        self.vx = (dx / dist) * speed
        self.vy = (dy / dist) * speed

        # 약간의 랜덤 편차 추가 (±5도) → 완벽한 에임은 피함
        angle_offset = math.radians(random.uniform(-5, 5))
        cos_a = math.cos(angle_offset)
        sin_a = math.sin(angle_offset)
        self.vx = self.vx * cos_a - self.vy * sin_a
        self.vy = self.vx * sin_a + self.vy * cos_a

    # ──────────────────────────────────────────────
    def update(self) -> None:
        """총알을 현재 속도 벡터 방향으로 이동하고, 화면 이탈 시 비활성화한다."""
        self.x += self.vx
        self.y += self.vy

        # 화면 경계 밖으로 나가면 제거
        margin = self.radius + 20
        if (self.x < -margin or self.x > SCREEN_WIDTH  + margin or
                self.y < -margin or self.y > SCREEN_HEIGHT + margin):
            self.active = False

    # ──────────────────────────────────────────────
    def draw(self, surface: pygame.Surface) -> None:
        """
        총알 본체와 발광 효과를 화면에 그린다.
        Args:
            surface: 렌더링 대상 pygame.Surface
        """
        ix, iy = int(self.x), int(self.y)

        # 외곽 발광
        glow_surf = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*COLOR_BULLET, 70),
                           (self.radius * 2, self.radius * 2), self.radius + 4)
        surface.blit(glow_surf, (ix - self.radius * 2, iy - self.radius * 2))

        # 총알 본체
        pygame.draw.circle(surface, COLOR_BULLET, (ix, iy), self.radius)

        # 총알 핵 (밝은 중심)
        pygame.draw.circle(surface, COLOR_BULLET_CORE, (ix, iy), max(2, self.radius - 3))
