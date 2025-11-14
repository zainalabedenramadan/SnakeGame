import random
import pygame
import sys
import cv2
import mediapipe as mp
from dataclasses import dataclass
from typing import List, Dict, Tuple

# إعدادات اللعبة باستخدام dataclass لتسهيل التعديل
@dataclass
class GameConfig:
    FPS: int = 5  # عدد الإطارات في الثانية
    WINDOW_WIDTH: int = 640  # عرض نافذة اللعبة
    WINDOW_HEIGHT: int = 480  # ارتفاع نافذة اللعبة
    CELL_SIZE: int = 10  # حجم كل خلية في شبكة اللعبة (لتحريك الثعبان على الشبكة)
    CELL_WIDTH: int = WINDOW_WIDTH // CELL_SIZE  # عدد الخلايا أفقيًا
    CELL_HEIGHT: int = WINDOW_HEIGHT // CELL_SIZE  # عدد الخلايا عموديًا

# تعريف الألوان المستخدمة في اللعبة
@dataclass
class Colors:
    WHITE: Tuple[int, int, int] = (255, 255, 255)
    BLACK: Tuple[int, int, int] = (0, 0, 0)
    RED: Tuple[int, int, int] = (255, 0, 0)
    GREEN: Tuple[int, int, int] = (0, 0, 255)
    DARKGREEN: Tuple[int, int, int] = (0, 155, 0)
    DARKGRAY: Tuple[int, int, int] = (40, 40, 40)
    YELLOW: Tuple[int, int, int] = (150, 75, 0)

# تعريف الاتجاهات المحتملة لتحرك الثعبان
class Direction:
    UP = 'up'
    DOWN = 'down'
    LEFT = 'left'
    RIGHT = 'right'

# إعدادات MediaPipe لاستخدام نموذج اليد
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class SnakeGame:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        # تحميل وتشغيل الموسيقى الخلفية
        pygame.mixer.music.load("game.mid")
        pygame.mixer.music.play(-1)

        # تحميل أصوات الأكل والخسارة
        self.eat_sound = pygame.mixer.Sound("eat.wav")
        self.gameover_sound = pygame.mixer.Sound("gameover.mp3")

        # حفظ إعدادات اللعبة والألوان
        self.config = GameConfig()
        self.colors = Colors()
        self.clock = pygame.time.Clock()

        # إعداد شاشة اللعبة
        self.screen = pygame.display.set_mode((self.config.WINDOW_WIDTH, self.config.WINDOW_HEIGHT))
        self.font = pygame.font.Font('freesansbold.ttf', 18)
        pygame.display.set_caption('Snake with Finger Control')

        # تحميل خلفية اللعبة وتغيير حجمها لتناسب النافذة
        self.background_image = pygame.image.load("g.jpg")
        self.background_image = pygame.transform.scale(self.background_image, (self.config.WINDOW_WIDTH, self.config.WINDOW_HEIGHT))

        # فتح الكاميرا
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("❌ فشل في فتح الكاميرا")
            sys.exit()

        # إعداد نموذج الكشف عن اليد في MediaPipe
        self.hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5)

    # دالة لتحديد الأصابع المرفوعة (تعيد قائمة من 0 أو 1 لكل إصبع)
    def fingers_up(self, hand_landmarks) -> List[int]:
        fingers = []
        tips_ids = [4, 8, 12, 16, 20]  # معرفات أطراف الأصابع
        # الإبهام (مقارنة الإحداثيات الأفقية)
        fingers.append(1 if hand_landmarks.landmark[tips_ids[0]].x < hand_landmarks.landmark[tips_ids[0] - 1].x else 0)
        # باقي الأصابع (مقارنة الإحداثيات الرأسية)
        for tip_id in tips_ids[1:]:
            tip = hand_landmarks.landmark[tip_id]
            pip = hand_landmarks.landmark[tip_id - 2]
            fingers.append(1 if tip.y < pip.y else 0)
        return fingers

    # دالة لإيجاد موقع عشوائي للـ "تفاحة" داخل شبكة اللعبة
    def get_random_location(self) -> Dict[str, int]:
        return {
            'x': random.randint(0, self.config.CELL_WIDTH - 1),
            'y': random.randint(0, self.config.CELL_HEIGHT - 1)
        }

    # دالة لرسم النتيجة على الشاشة
    def draw_score(self, score: int):
        score_text = self.font.render(f'Score: {score}', True, self.colors.WHITE)
        self.screen.blit(score_text, (self.config.WINDOW_WIDTH - 150, 10))

    # دالة لرسم الثعبان (الرأس بلون مختلف)
    def draw_worm(self, worm_coords: List[Dict[str, int]]):
        for i, coord in enumerate(worm_coords):
            x = coord['x'] * self.config.CELL_SIZE + self.config.CELL_SIZE // 2
            y = coord['y'] * self.config.CELL_SIZE + self.config.CELL_SIZE // 2
            color = self.colors.YELLOW if i == 0 else self.colors.GREEN
            radius = self.config.CELL_SIZE // 2
            pygame.draw.circle(self.screen, color, (x, y), radius)

    # دالة لرسم التفاحة في موقعها
    def draw_apple(self, coord: Dict[str, int]):
        x = coord['x'] * self.config.CELL_SIZE + self.config.CELL_SIZE // 2
        y = coord['y'] * self.config.CELL_SIZE + self.config.CELL_SIZE // 2
        radius = self.config.CELL_SIZE // 2
        pygame.draw.circle(self.screen, self.colors.RED, (x, y), radius)

    # رسم شبكة اللعبة للمساعدة في التوجيه
    def draw_grid(self):
        for x in range(0, self.config.WINDOW_WIDTH, self.config.CELL_SIZE):
            pygame.draw.line(self.screen, self.colors.DARKGRAY, (x, 0), (x, self.config.WINDOW_HEIGHT))
        for y in range(0, self.config.WINDOW_HEIGHT, self.config.CELL_SIZE):
            pygame.draw.line(self.screen, self.colors.DARKGRAY, (0, y), (self.config.WINDOW_WIDTH, y))

    # شاشة البداية مع رسالة تحفيزية للتحكم باللعبة عبر اليد
    def show_start_screen(self):
        title_font = pygame.font.Font('freesansbold.ttf', 80)
        title_surf = title_font.render('SNAKE FUN', True, self.colors.DARKGREEN)
        title_rect = title_surf.get_rect(center=(self.config.WINDOW_WIDTH // 2, self.config.WINDOW_HEIGHT // 2))
        self.screen.fill(self.colors.BLACK)
        self.screen.blit(title_surf, title_rect)
        
        press_key_surf = self.font.render('Wave your index finger to play...', True, self.colors.YELLOW)
        press_key_rect = press_key_surf.get_rect(center=(self.config.WINDOW_WIDTH // 2, self.config.WINDOW_HEIGHT - 30))
        self.screen.blit(press_key_surf, press_key_rect)
        
        pygame.display.update()
        pygame.time.wait(2000)

    # شاشة نهاية اللعبة مع تشغيل صوت الخسارة
    def show_game_over_screen(self):
        self.gameover_sound.play()
        font = pygame.font.Font('freesansbold.ttf', 50)
        text = font.render("Game Over", True, self.colors.WHITE)
        rect = text.get_rect(center=(self.config.WINDOW_WIDTH // 2, self.config.WINDOW_HEIGHT // 2))
        self.screen.fill(self.colors.BLACK)
        self.screen.blit(text, rect)
        pygame.display.update()
        pygame.time.wait(3000)

    # الحلقة الرئيسية للعبة
    def run_game(self):
        # تحديد موقع بداية الثعبان عشوائيًا داخل الشبكة
        startx = random.randint(5, self.config.CELL_WIDTH - 6)
        starty = random.randint(5, self.config.CELL_HEIGHT - 6)

        # إعداد قائمة إحداثيات جسم الثعبان (3 خلايا في البداية)
        worm_coords = [{'x': startx, 'y': starty}, {'x': startx - 1, 'y': starty}, {'x': startx - 2, 'y': starty}]
        direction = Direction.RIGHT  # الاتجاه الابتدائي للحركة

        # تعيين موقع تفاحة عشوائي
        apple = self.get_random_location()

        while True:
            # التعامل مع أحداث pygame (مثل إغلاق النافذة)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.terminate()

            # قراءة إطار من كاميرا الويب
            ret, frame = self.cap.read()
            if not ret:
                print("❌ فشل في قراءة صورة من الكاميرا")
                break

            frame = cv2.flip(frame, 1)  # عكس الإطار أفقيًا (مرآة)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # تحويل للألوان المناسبة للنموذج

            # استخدام MediaPipe لاكتشاف اليد ومعالمها
            results = self.hands.process(rgb_frame)
            print(results)  # طباعة النتائج (للتصحيح)

            # إذا تم اكتشاف يد واحدة أو أكثر
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # رسم المعالم على صورة الكاميرا
                    mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    # تحديد الأصابع المرفوعة
                    fingers = self.fingers_up(hand_landmarks)

                    # تعيين اتجاه الثعبان بناءً على شكل الأصابع المرفوعة
                    if fingers == [0, 1, 0, 0, 0]:  # إصبع السبابة فقط مرفوع
                        direction = Direction.RIGHT
                    elif fingers == [0, 1, 1, 0, 0]:  # السبابة والوسطى مرفوعتان
                        direction = Direction.LEFT
                    elif fingers == [0, 0, 0, 0, 0]:  # جميع الأصابع مغلقة
                        direction = Direction.UP
                    elif fingers == [1, 1, 1, 1, 1]:  # كل الأصابع مرفوعة
                        direction = Direction.DOWN

            # عرض صورة الكاميرا مع رسم المعالم
            cv2.imshow("Camera Feed", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):  # الخروج عند الضغط على 'q'
                break

            head = worm_coords[0]

            # التحقق من الاصطدام بجدار النافذة (نهاية اللعبة)
            if head['x'] in (-1, self.config.CELL_WIDTH) or head['y'] in (-1, self.config.CELL_HEIGHT):
                break
            # التحقق من الاصطدام بنفس الثعبان (نهاية اللعبة)
            for segment in worm_coords[1:]:
                if segment == head:
                    break

            # إذا أكل الثعبان التفاحة
            if head == apple:
                apple = self.get_random_location()  # إعادة تعيين التفاحة في مكان جديد
                self.eat_sound.play()  # تشغيل صوت الأكل
            else:
                worm_coords.pop()  # إزالة آخر جزء من جسم الثعبان (الثعبان لا يكبر)

            # تحريك رأس الثعبان في الاتجاه الحالي
            new_head = head.copy()
            if direction == Direction.UP:
                new_head['y'] -= 1
            elif direction == Direction.DOWN:
                new_head['y'] += 1
            elif direction == Direction.RIGHT:
                new_head['x'] += 1
            elif direction == Direction.LEFT:
                new_head['x'] -= 1

            # إضافة الرأس الجديد في بداية القائمة (الثعبان يتحرك)
            worm_coords.insert(0, new_head)

            # رسم الخلفية، الثعبان، التفاحة، والنتيجة على الشاشة
            self.screen.blit(self.background_image, (0, 0))
            self.draw_worm(worm_coords)
            self.draw_apple(apple)
            self.draw_score((len(worm_coords) - 3) * 10)
            pygame.display.update()

            # ضبط سرعة اللعبة حسب FPS
            self.clock.tick(self.config.FPS)

    # دالة لإنهاء اللعبة بشكل نظيف
    def terminate(self):
        pygame.mixer.music.stop()
        self.cap.release()  # إغلاق الكاميرا
        cv2.destroyAllWindows()  # إغلاق نوافذ OpenCV
        pygame.quit()
        sys.exit()

    # الدالة الرئيسية لتشغيل اللعبة
    def main(self):
        self.show_start_screen()  # عرض شاشة البداية
        while True:
            self.run_game()  # بدء اللعبة
            self.show_game_over_screen()  # عرض شاشة نهاية اللعبة بعد الخسارة

if __name__ == '__main__':
    game = SnakeGame()
    game.main()
