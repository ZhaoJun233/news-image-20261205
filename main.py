from functools import cache
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


SIZE = 1024
MARGIN = 34
RIGHT = SIZE - MARGIN
PAPER = "#F7F3E8"
INK = "#181817"
NAVY = "#1B2A4A"
RED = "#8B1A1A"
FONTS = Path("/usr/share/fonts/truetype/dejavu")
OUTPUT = Path("/output/entry.png")


@cache
def get_font(face, size):
    path = FONTS / f"DejaVu{face}.ttf"
    if not path.is_file():
        return ImageFont.load_default(size=size)
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.BASIC)


def ink_width(text, font):
    left, _, right, _ = font.getbbox(text)
    return max(right, ceil(font.getlength(text))) - min(0, left)


def word_wrap(text, font, width):
    lines = []
    for paragraph in text.splitlines():
        if paragraph and ink_width(paragraph, font) <= width:
            lines.append(paragraph)
            continue
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if ink_width(candidate, font) <= width:
                line = candidate
                continue
            if not line or ink_width(word, font) > width:
                raise ValueError(f"Word too wide for {width}px: {word!r}")
            lines.append(line)
            line = word
        if line:
            lines.append(line)
    return lines


class FrontPage:
    def __init__(self):
        self.image = Image.new("RGB", (SIZE, SIZE), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.frames = []

    def reserve(self, frame):
        left, top, right, bottom = frame
        if not (MARGIN <= left < right <= RIGHT and MARGIN - 4 <= top < bottom <= SIZE - 28):
            raise ValueError(f"Block outside page margins: {frame}")
        for old_left, old_top, old_right, old_bottom in self.frames:
            if left < old_right and right > old_left and top < old_bottom and bottom > old_top:
                raise ValueError(f"Overlapping blocks: {frame} and {(old_left, old_top, old_right, old_bottom)}")
        self.frames.append(frame)

    def rule(self, top, height=1, left=MARGIN, right=RIGHT):
        self.rect((left, top, right, top + height), INK)

    def rect(self, frame, color):
        self.reserve(frame)
        left, top, right, bottom = frame
        self.draw.rectangle((left, top, right - 1, bottom - 1), fill=color)

    def illustration(self, frame, painter):
        self.reserve(frame)
        left, top, right, bottom = frame
        scene = Scene(right - left, bottom - top)
        painter(scene)
        self.image.paste(scene.finish(), (left, top))

    def text(self, text, frame, font, *, line_height=20, max_lines=1, align="left", ink=INK, italic=False):
        left, top, right, bottom = frame
        width = right - left
        inset = 4
        lines = word_wrap(text, font, width - (2 * inset if italic else 0))
        if not 1 <= len(lines) <= max_lines or (italic and len(lines) != 1):
            raise ValueError(f"Expected at most {max_lines} lines in {frame}: {lines!r}")

        bounds = [font.getbbox(line, anchor="ls") for line in lines]
        first_baseline = top + max(-font.getbbox("H", anchor="ls")[1], -bounds[0][1])
        placements = []
        previous_bottom = top
        for index, (line, (bearing, ascender, far_edge, descender)) in enumerate(zip(lines, bounds)):
            baseline = first_baseline + index * line_height
            line_width = far_edge - bearing
            offset = {"left": 0, "right": width - line_width, "center": (width - line_width) // 2}[align]
            start = left + offset - bearing
            if not (left <= start + bearing and start + far_edge <= right
                    and previous_bottom <= baseline + ascender <= baseline + descender <= bottom):
                raise ValueError(f"Text outside block or overlapping in {frame}: {line!r}")
            placements.append((start, baseline, line))
            previous_bottom = baseline + descender

        self.reserve(frame)
        for start, baseline, line in placements:
            if italic:
                mask = Image.new("L", (width, bottom - top))
                ImageDraw.Draw(mask).text((inset + start - left, baseline - top), line, font=font, anchor="ls", fill=255)
                lean = 0.21
                mask = mask.transform(mask.size, Image.Transform.AFFINE,
                                      (1, lean, -lean * (baseline - top), 0, 1, 0), Image.Resampling.BICUBIC)
                self.image.paste(ink, frame, mask)
            else:
                self.draw.text((start, baseline), line, font=font, anchor="ls", fill=ink)


class Scene:
    scale = 3

    def __init__(self, width, height):
        self.size = width, height
        self.image = Image.new("RGB", tuple(dimension * self.scale for dimension in self.size), PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def coords(self, values):
        return tuple(round(value * self.scale) for value in values)

    def polygon(self, color, *points):
        self.draw.polygon([self.coords(point) for point in points], fill=color)

    def rect(self, color, left, top, right, bottom):
        self.draw.rectangle(self.coords((left, top, right, bottom)), fill=color)

    def oval(self, color, left, top, right, bottom):
        self.draw.ellipse(self.coords((left, top, right, bottom)), fill=color)

    def line(self, color, *points, width=1):
        self.draw.line([self.coords(point) for point in points], fill=color, width=max(1, round(width * self.scale)))

    def finish(self):
        return self.image.resize(self.size, Image.Resampling.LANCZOS)


def hormuz(scene):
    width, height = scene.size
    for top, bottom, color in (
        (0, 34, "#AAB5BE"), (34, 76, "#BCC2C3"), (76, 112, "#C9CAC2"),
        (112, 147, "#D8D3C4"), (147, 179, "#E5DCCA"),
        (179, 201, "#798997"), (201, 224, "#627587"), (224, 254, "#4D647B"),
        (254, 284, "#3C526C"), (284, height, "#2C415D"),
    ):
        scene.rect(color, 0, top, width, bottom)
    scene.oval("#F2E9D4", 351, 40, 447, 136)
    for left, top, length in ((13, 46, 91), (43, 74, 55), (369, 57, 87), (326, 96, 131),
                              (444, 117, 74), (20, 132, 123), (290, 148, 151), (143, 160, 95)):
        scene.polygon("#DFDDD2", (left, top), (left + length * 0.65, top - 1),
                      (left + length, top), (left + length * 0.22, top + 2))

    scene.polygon("#A4A8A8", (0, 151), (36, 147), (56, 154), (71, 153), (115, 169),
                  (136, 165), (188, 179), (0, 184))
    scene.polygon("#879198", (0, 165), (38, 162), (79, 174), (105, 173), (135, 180), (0, 185))
    scene.line("#E4DED0", (0, 180), (width, 180), width=0.8)

    scene.polygon("#52647A", (397, 176), (508, 176), (499, 184), (409, 184))
    scene.rect("#52647A", 407, 168, 422, 176)
    scene.rect("#52647A", 411, 163, 420, 170)
    scene.rect("#52647A", 412, 158, 414, 164)
    scene.rect("#52647A", 434, 174, 491, 176)
    for left in (438, 456, 474, 489):
        scene.line("#52647A", (left, 174), (left, 169), width=0.8)
    scene.line("#AFB3AA", (416, 181), (499, 181), width=0.65)

    for row, top in enumerate(range(188, height, 5)):
        spacing = 25 + 4 * row
        for column, left in enumerate(range(-24 + (row * 17) % spacing, width, spacing)):
            length = 9 + (row * 19 + column * 11) % (15 + row * 2)
            ripple = "#A4ADAA" if (column + 2 * row) % 5 == 0 else "#7D91A0"
            if top > 240:
                ripple = "#73899A" if (column + row) % 4 == 0 else "#556E86"
            scene.polygon(ripple, (left, top), (left + length * 0.6, top - 0.65),
                          (left + length, top), (left + length * 0.38, top + 0.8))

    scene.polygon("#8EA2AA", (357, 226), (325, 242), (300, 249), (278, 266), (205, 285),
                  (248, 267), (267, 256), (305, 244), (338, 229))
    scene.polygon("#E3E0D0", (357, 224), (344, 232), (321, 234), (302, 245), (270, 253),
                  (290, 243), (319, 230), (337, 226))
    scene.line("#B3BEBC", (335, 239), (321, 245), (310, 246), (286, 261), width=1.1)
    scene.line("#A8B6B9", (264, 272), (242, 279), (223, 287), width=0.9)
    scene.polygon("#1B2A4A", (325, 224), (372, 217), (387, 212), (379, 224), (338, 232))
    scene.polygon("#E4DDCA", (327, 222), (361, 218), (384, 213), (368, 220), (332, 227))
    scene.polygon("#8B1A1A", (336, 227), (378, 219), (375, 222), (341, 230))
    scene.polygon("#F0E7D3", (344, 222), (346, 211), (361, 208), (369, 218))
    scene.polygon("#405875", (350, 213), (360, 211), (364, 216), (349, 218))
    scene.line(NAVY, (353, 210), (351, 201), (359, 199), width=1.15)
    scene.rect(RED, 350, 200, 353, 202)

    scene.polygon("#263855", (181, 104), (117, 48), (138, 45), (245, 105), (258, 120))
    scene.polygon("#364964", (117, 48), (138, 45), (205, 83), (188, 79))
    scene.polygon("#192740", (145, 107), (96, 61), (116, 61), (167, 104))
    scene.polygon(NAVY, (130, 113), (120, 100), (92, 99), (72, 93), (76, 107), (111, 124))
    scene.polygon(NAVY, (91, 106), (158, 100), (214, 99), (273, 105), (305, 109), (323, 116),
                  (358, 122), (368, 127), (345, 129), (308, 125), (268, 126), (221, 126),
                  (162, 122), (107, 119), (87, 114))
    scene.polygon("#17243B", (183, 117), (244, 119), (175, 160), (148, 162), (156, 150))
    scene.polygon("#394B65", (156, 150), (183, 117), (196, 119), (166, 151), (148, 162))
    scene.polygon("#4B6076", (259, 108), (273, 101), (290, 103), (307, 111), (308, 115), (285, 114))
    scene.line("#82909A", (268, 107), (278, 105), (291, 108), width=0.9)
    scene.line("#647389", (107, 110), (174, 105), (242, 109), width=0.75)


def fujian(scene):
    width, height = scene.size
    scene.rect("#9EA3A2", 0, 0, width, height)
    scene.polygon("#C0BCAF", (0, 16), (38, 7), (64, 16), (86, 4), (142, 0), (192, 4),
                  (222, 21), (263, 19), (263, 60), (0, 59))
    scene.oval("#65717A", 49, 7, 217, 151)
    scene.rect("#65717A", 49, 80, 217, height)
    scene.oval("#27354A", 59, 17, 207, 143)
    scene.rect("#27354A", 59, 80, 207, height)
    scene.oval("#18263A", 72, 25, 194, 127)
    scene.rect("#18263A", 72, 77, 194, height)
    scene.polygon("#576375", (117, 71), (155, 71), (247, height), (19, height))
    scene.line("#AAB0AB", (117, 71), (19, height), width=1)
    scene.line("#AAB0AB", (155, 71), (247, height), width=1)
    for top, bottom in ((75, 77), (80, 84), (89, 94), (101, 107)):
        run = (bottom - 71) * 0.07
        scene.polygon("#E7DDC4", (137 - run, top), (137 + run, top), (137 + run, bottom), (137 - run, bottom))
    scene.rect("#A8A99F", 105, 58, 150, 76)
    scene.polygon("#788390", (150, 62), (162, 62), (169, 69), (169, 76), (150, 76))
    scene.rect(NAVY, 158, 65, 164, 69)
    scene.oval("#202B3F", 111, 73, 120, 81)
    scene.oval("#202B3F", 156, 73, 165, 81)
    scene.polygon("#B45127", (100, 72), (94, 65), (96, 54), (102, 63), (105, 51), (101, 43),
                  (112, 50), (116, 58), (121, 40), (126, 56), (132, 64), (132, 74), (119, 79), (108, 78))
    scene.polygon("#F0B959", (105, 73), (105, 64), (111, 69), (115, 60), (117, 52),
                  (120, 65), (125, 68), (124, 74), (114, 78))
    scene.polygon("#F6D992", (110, 75), (113, 68), (117, 70), (119, 66), (120, 74), (116, 77))


def kyiv(scene):
    width, height = scene.size
    scene.rect("#C8C9C3", 0, 0, width, height)
    scene.rect("#DAD6C9", 0, 25, width, 51)
    for left, top, breadth in ((0, 47, 11), (15, 36, 17), (36, 42, 13), (86, 40, 14), (104, 45, 17)):
        scene.rect("#8B969E", left, top, left + breadth, height)
    for left, top, right, bottom in ((56, 24, 71, 51), (61, 21, 78, 40), (71, 13, 90, 33), (84, 8, 110, 26),
                                     (91, 6, 117, 20)):
        scene.oval("#757F86", left, top, right, bottom)
    for bounds in ((63, 31, 75, 43), (76, 21, 96, 32), (92, 15, 113, 25)):
        scene.oval("#8F9798", *bounds)
    scene.rect("#4B5D72", 8, 54, 38, height)
    scene.rect("#4B5D72", 82, 57, 115, height)
    scene.polygon(NAVY, (39, height), (39, 44), (51, 44), (55, 49), (61, 42), (67, 50),
                  (78, 48), (78, height))
    scene.polygon(RED, (51, 44), (55, 48), (61, 41), (67, 49), (63, 51), (56, 52))
    for left, top, columns in ((13, 62, 4), (45, 57, 5), (88, 64, 4)):
        for row in range(2):
            for column in range(columns):
                window = left + column * 6
                sill = top + row * 8
                scene.rect("#BCBDBC", window, sill, window + 2, sill + 3)
    scene.rect(NAVY, 0, 79, width, height)


def reko_diq(scene):
    width, height = scene.size
    scene.rect("#DCD7C9", 0, 0, width, height)
    scene.oval("#F4ECD7", 14, 8, 33, 27)
    scene.polygon("#ABA79D", (0, 51), (17, 38), (31, 28), (46, 39), (59, 35), (76, 47),
                  (96, 26), (103, 31), (121, 40), (121, 64), (0, 64))
    scene.polygon("#92938F", (0, 54), (29, 41), (43, 46), (60, 43), (80, 51), (110, 39),
                  (121, 43), (121, 64), (0, 64))
    scene.rect("#BDB5A4", 0, 60, width, height)
    scene.line("#E1D8C3", (22, 65), (69, 63), (103, 66), width=1)
    scene.line(NAVY, (46, 66), (56, 26), (67, 26), (76, 66), width=2)
    scene.line(NAVY, (47, 64), (69, 44), (54, 44), (76, 64), width=1.5)
    scene.line(NAVY, (51, 55), (72, 55), width=1.2)
    scene.rect(NAVY, 53, 24, 71, 29)
    scene.oval("#40536A", 57, 17, 66, 26)
    scene.oval("#DCD7C9", 60, 20, 63, 23)
    scene.line(NAVY, (65, 21), (97, 55), width=1)
    scene.rect("#4C5B6B", 86, 56, 105, 64)
    scene.polygon(NAVY, (84, 56), (90, 52), (102, 52), (108, 56))
    for left in range(6, 122, 12):
        top = 69 - (left > 54)
        scene.line(NAVY, (left, top), (left, top + 11), width=1.2)
    scene.line(NAVY, (0, 73), (width, 71), width=0.8)
    scene.line(NAVY, (0, 77), (width, 75), width=0.8)


def render_front_page():
    page = FrontPage()
    serif = get_font("Serif-Bold", 31)
    body = get_font("Sans", 15)
    label = get_font("Sans-Bold", 13)
    small = get_font("Sans", 12)

    page.rule(31, 5)
    page.text("THE GLOBAL HERALD", (MARGIN, 48, RIGHT, 108), get_font("Serif-Bold", 72), align="center")
    page.rule(116)
    page.text("Saturday, 5 December 2026", (MARGIN, 128, 490, 148), get_font("Sans", 17))
    page.text("WORLD NEWS IN ONE PAGE", (534, 129, RIGHT, 147), label, align="right", ink=NAVY)
    page.rule(156, 4)

    page.text("MIDDLE EAST  /  AVIATION", (MARGIN, 174, 455, 190), label, ink=RED)
    page.text("US F-16 crashes\nnear the Strait\nof Hormuz", (MARGIN, 199, 455, 338),
              get_font("Serif-Bold", 46), line_height=48, max_lines=3)
    page.text("Pilot rescued by boat off Oman", (MARGIN, 347, 455, 373), get_font("Serif", 19), italic=True)
    page.rule(379, left=MARGIN, right=88)
    page.text("A US Air Force F-16 went down on Friday near the Strait of Hormuz. The pilot was rescued "
              "by boat off the Omani coast.", (MARGIN, 395, 421, 452), body, max_lines=3)
    page.text("The cause is under investigation. The crash comes amid high Gulf tensions and reports of "
              "tanker incidents nearby.", (MARGIN, 460, 421, 517), body, max_lines=3)
    page.illustration((472, 174, RIGHT, 482), hormuz)
    page.text("ILLUSTRATION  /  An F-16 and a rescue boat off the coast of Oman.",
              (472, 492, RIGHT, 510), small, ink=NAVY)

    page.rule(526, 2)
    page.text("CHINA", (MARGIN, 539, 705, 555), label, ink=RED)
    page.text("Truck fire in Fujian tunnel kills 26", (MARGIN, 561, 710, 598), get_font("Serif-Bold", 34))
    page.text("A lorry caught fire on Friday evening in a highway tunnel in Fujian province, "
              "south-east China. Twenty-six people were killed.",
              (MARGIN, 612, 680, 651), body, max_lines=3)
    page.illustration((727, 539, RIGHT, 646), fujian)

    page.rule(660)
    page.rect((511, 671, 512, 819), INK)
    page.text("UKRAINE", (MARGIN, 674, 496, 691), label, ink=RED)
    page.text("Russian strikes hit Kyiv", (MARGIN, 699, 496, 734), serif)
    page.text("A Russian missile killed at least four at a Kyiv mall. Overnight, drones and missiles killed "
              "at least 12 in all across Ukraine. A dam at Kaniv on the Dnipro was damaged.",
              (MARGIN, 743, 365, 822), body, line_height=19, max_lines=4)
    page.illustration((375, 737, 496, 819), kyiv)

    page.text("PAKISTAN", (526, 674, RIGHT, 691), label, ink=RED)
    page.text("Gunmen seize hostages", (526, 699, RIGHT, 734), serif)
    page.text("Separatists took hostages, including foreign workers, at the Reko Diq copper-gold mine "
              "in Balochistan. Security forces moved in during the siege.",
              (526, 743, 857, 822), body, line_height=19, max_lines=4)
    page.illustration((869, 737, RIGHT, 819), reko_diq)

    page.rule(832, 2)
    page.text("IN BRIEF", (MARGIN, 843, 129, 861), get_font("Sans-Bold", 15), ink=RED)
    page.rule(849, left=134)
    briefs = (
        ("WHITE HOUSE", "Mike Waltz named White House press secretary, starting 1 January 2027."),
        ("US COURTS", "John Bolton sentenced to six months in prison in a classified-documents case."),
        ("RUSSIA", "Blast kills five at Russia’s Sarov nuclear research centre; no radiation release reported."),
        ("SPACE", "China’s Tianwen-2 spacecraft samples near-Earth asteroid Kamo’oalewa."),
        ("UK INTELLIGENCE", "Britain’s MI6 chief says more than 600,000 Russian troops have been killed in Ukraine since 2022."),
    )
    for index, (topic, story) in enumerate(briefs):
        top = 866 + 19 * index
        page.rect((MARGIN, top + 4, MARGIN + 5, top + 9), RED)
        page.text(topic, (48, top + 1, 186, top + 16), get_font("Sans-Bold", 12), ink=NAVY)
        page.text(story, (190, top, RIGHT, top + 17), get_font("Sans", 14))

    page.rule(968)
    page.text("Compiled from reports of 5 December 2026  |  The Global Herald",
              (MARGIN, 979, RIGHT, 996), small, align="center", ink=NAVY)
    return page.image


def main():
    image = render_front_page()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT, format="PNG", optimize=True)
    OUTPUT.chmod(0o644)


if __name__ == "__main__":
    main()
