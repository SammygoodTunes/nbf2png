
# NBFP: Nitro Basic File Palette
# 2 bytes per color:
# XBBBBBGG GGGRRRRR
# R = bgr & 0x1f
# G = bgr & 0x3e0 >> 5
# B = bgr & 0x7c00 >> 10

# NBFC: Nitro Basic File Character (Tiles)
# 0x40 (64) bytes per tile

# NBFS: Nitro Basic File Screen
# 2 bytes per tile (for 256x192 screen)
# PPPPYXNN NNNNNNNN
# P = Palette Index (from NBFP)
# X = X Flip
# Y = Y Flip
# N = Tile Index (from NBFC)
# ----

import PIL.Image
import PIL.ImageColor
import os
from os.path import join
import glob
from ndspy import rom, narc, lz10
import argparse

class MapEntry:
    def __init__(self, value: bytes):
        be_value = value[1] << 8 | value[0]
        self.tile = be_value & 0x3ff
        self.x = be_value >> 10 & 0x1
        self.y = be_value >> 11 & 0x1
        self.pal = be_value >> 12 & 0xf

class Map2D:

    def __init__(self):
        self.palette = []
        self.tiles = []
        self.map = []

    def read_nbfp(self, tex_folder: narc.NARC, file: str):
        data = tex_folder.getFileByName(file)
        for i in range(len(data) // 2):
            rgb = data[i * 2 + 1] << 8 | data[i * 2]
            b = (rgb >> 10) * 8
            g = (rgb >> 5 & 0x1f ) * 8
            r = (rgb & 0x1f) * 8
            self.palette.append((r, g, b))

    def read_nbfc(self, tex_folder: narc.NARC, file: str):
        data = tex_folder.getFileByName(file)
        for i in range(len(data) // 0x40):
            self.tiles.append([])
            for j in range(0x40):
                self.tiles[i].append(self.palette[data[i * 0x40 + j]])

    def read_nbfs(self, tex_folder: narc.NARC, file: str):
        data = tex_folder.getFileByName(file)
        for i in range(len(data) // 0x2):
            map_entry = MapEntry(data[i * 2:i * 2 + 2])
            self.map.append(map_entry)

    def to_png(self, name):
        img = PIL.Image.new("RGB", (256, 192), "#ffffff")
        for i in range(len(self.map)):
            map_ = self.map[i]
            for j in range(len(self.tiles[map_.tile])):
                if map_.x:
                    x = 8 * (i % 32) + (7 - (j % 8))
                else:
                    x = 8 * (i % 32) + j % 8
                if map_.y:
                    y = i // 32 * 8 + (7 - j // 8)
                else:
                    y = i // 32 * 8 + j // 8
                if x > 255 or y > 191:
                    break
                img.putpixel((x, y), self.tiles[map_.tile][j])
        img.save(f"output/{name}.png")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('rom_path', type=str, help='Path to Phantom Hourglass ROM')
    args = parser.parse_args()
    romFile = rom.NintendoDSRom.fromFile(args.rom_path)
    folders = romFile.filenames.subfolder('Map2D').folders
    
    if not os.path.exists("output"):
        os.mkdir("output")
    
    for folder in folders:
        name = folder[0]
        narcs = folder[1].files
        for n in narcs:
            tex_narc = narc.NARC(lz10.decompress(romFile.getFileByName(f'Map2D/{name}/{n}')))
            map2d = Map2D()
            tex_name, ext = tex_narc.filenames.files[0].split('.')
            if 'nbf' not in ext:
                continue
            print(f'Extracting 2d map in {name}/{n} to {join(os.getcwd(), join('output', f"{name}_{n}.png"))}')
            map2d.read_nbfp(tex_narc, f'{tex_name}.nbfp')
            map2d.read_nbfc(tex_narc, f'{tex_name}.nbfc')
            map2d.read_nbfs(tex_narc, f'{tex_name}.nbfs')
            map2d.to_png(f'{name}_{n}')
                
if __name__ == '__main__':
    main()
