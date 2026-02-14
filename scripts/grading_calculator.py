#!/usr/bin/env python3
"""
放码计算器
根据尺码表自动计算各裁片的放码量
"""
import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional

# 标准女装尺码表（中国）
STANDARD_WOMEN_SIZES = {
    "S":   {"bust": 84, "waist": 68, "hip": 90,  "shoulder": 37, "back_length": 39, "sleeve": 57},
    "M":   {"bust": 88, "waist": 72, "hip": 94,  "shoulder": 38, "back_length": 39.5, "sleeve": 57.5},
    "L":   {"bust": 92, "waist": 76, "hip": 98,  "shoulder": 39, "back_length": 40, "sleeve": 58},
    "XL":  {"bust": 96, "waist": 80, "hip": 102, "shoulder": 40, "back_length": 40.5, "sleeve": 58.5},
    "2XL": {"bust": 100, "waist": 84, "hip": 106, "shoulder": 41, "back_length": 41, "sleeve": 59},
    "3XL": {"bust": 104, "waist": 88, "hip": 110, "shoulder": 42, "back_length": 41.5, "sleeve": 59.5},
}

# 标准男装尺码表
STANDARD_MEN_SIZES = {
    "S":   {"bust": 92, "waist": 78, "hip": 94,  "shoulder": 42, "back_length": 42, "sleeve": 60},
    "M":   {"bust": 96, "waist": 82, "hip": 98,  "shoulder": 43, "back_length": 43, "sleeve": 61},
    "L":   {"bust": 100, "waist": 86, "hip": 102, "shoulder": 44, "back_length": 44, "sleeve": 62},
    "XL":  {"bust": 104, "waist": 90, "hip": 106, "shoulder": 45, "back_length": 45, "sleeve": 63},
    "2XL": {"bust": 108, "waist": 94, "hip": 110, "shoulder": 46, "back_length": 46, "sleeve": 64},
    "3XL": {"bust": 112, "waist": 98, "hip": 114, "shoulder": 47, "back_length": 47, "sleeve": 65},
}


class GradingCalculator:
    """放码计算器"""
    
    def __init__(self, size_chart: Optional[Dict] = None, gender: str = "women"):
        """
        初始化计算器
        
        Args:
            size_chart: 自定义尺码表，不传则使用标准尺码表
            gender: "women" 或 "men"
        """
        if size_chart:
            self.size_chart = size_chart
        else:
            self.size_chart = STANDARD_WOMEN_SIZES if gender == "women" else STANDARD_MEN_SIZES
    
    def calculate_grading(self, base_size: str, target_size: str, pieces: List[Dict]) -> Dict:
        """
        计算放码方案
        
        Args:
            base_size: 基础尺码（如"L"）
            target_size: 目标尺码（如"2XL"）
            pieces: 裁片列表
            
        Returns:
            放码方案字典
        """
        base = self.size_chart.get(base_size)
        target = self.size_chart.get(target_size)
        
        if not base or not target:
            raise ValueError(f"尺码不在尺码表中: {base_size} 或 {target_size}")
        
        # 计算总增量
        diffs = {
            "bust": target["bust"] - base["bust"],
            "waist": target["waist"] - base["waist"],
            "hip": target["hip"] - base["hip"],
            "shoulder": target["shoulder"] - base["shoulder"],
            "back_length": target["back_length"] - base["back_length"],
            "sleeve": target["sleeve"] - base["sleeve"],
        }
        
        # 半围计算（因为裁片是半片）
        half_diffs = {
            "bust": diffs["bust"] / 2,
            "waist": diffs["waist"] / 2,
            "hip": diffs["hip"] / 2,
        }
        
        # 计算每个裁片的放码
        piece_gradings = []
        for piece in pieces:
            grading = self._calculate_piece_grading(piece, half_diffs, diffs)
            piece_gradings.append(grading)
        
        return {
            "base_size": base_size,
            "target_size": target_size,
            "size_differences": diffs,
            "half_differences": half_diffs,
            "pieces": piece_gradings,
            "summary": self._generate_summary(diffs, piece_gradings)
        }
    
    def _calculate_piece_grading(self, piece: Dict, half_diffs: Dict, full_diffs: Dict) -> Dict:
        """计算单个裁片的放码"""
        piece_name = piece.get("name", "未知裁片")
        piece_type = self._classify_piece(piece_name)
        
        grading = {
            "piece_name": piece_name,
            "piece_type": piece_type,
            "instructions": [],
            "adjustments": {}
        }
        
        if piece_type == "front":
            # 前片放码
            grading["adjustments"] = {
                "side_seam": round(half_diffs["bust"] * 0.4, 2),  # 侧缝外移
                "shoulder": round(full_diffs["shoulder"] * 0.5, 2),  # 肩宽
                "hem": round(half_diffs["waist"] * 0.4, 2),  # 下摆
                "length": round(full_diffs["back_length"], 2),  # 衣长
            }
            grading["instructions"] = [
                f"侧缝外移: +{grading['adjustments']['side_seam']}cm",
                f"肩端点外移: +{grading['adjustments']['shoulder']}cm",
                f"下摆外移: +{grading['adjustments']['hem']}cm",
                f"衣长增加: +{grading['adjustments']['length']}cm",
            ]
            
        elif piece_type == "back":
            # 后片放码
            grading["adjustments"] = {
                "side_seam": round(half_diffs["bust"] * 0.4, 2),
                "shoulder": round(full_diffs["shoulder"] * 0.5, 2),
                "hem": round(half_diffs["waist"] * 0.4, 2),
                "length": round(full_diffs["back_length"], 2),
            }
            grading["instructions"] = [
                f"侧缝外移: +{grading['adjustments']['side_seam']}cm",
                f"肩端点外移: +{grading['adjustments']['shoulder']}cm",
                f"下摆外移: +{grading['adjustments']['hem']}cm",
                f"衣长增加: +{grading['adjustments']['length']}cm",
            ]
            
        elif piece_type == "side_panel":
            # 侧片（如果有的话）
            grading["adjustments"] = {
                "side_seam": round(half_diffs["bust"] * 0.2, 2),
                "hem": round(half_diffs["waist"] * 0.2, 2),
                "length": round(full_diffs["back_length"], 2),
            }
            grading["instructions"] = [
                f"两侧外移: +{grading['adjustments']['side_seam']}cm",
                f"下摆外移: +{grading['adjustments']['hem']}cm",
                f"衣长增加: +{grading['adjustments']['length']}cm",
            ]
            
        elif piece_type == "sleeve":
            # 袖子
            grading["adjustments"] = {
                "width": round(half_diffs["bust"] * 0.35, 2),  # 袖肥
                "length": round(full_diffs["sleeve"], 2),  # 袖长
            }
            grading["instructions"] = [
                f"袖肥增加: +{grading['adjustments']['width']}cm",
                f"袖长增加: +{grading['adjustments']['length']}cm",
                "注意: 袖山弧线和袖笼要匹配调整",
            ]
            
        elif piece_type == "collar":
            # 领子
            grading["adjustments"] = {
                "length": round(half_diffs["bust"] * 0.15, 2),
            }
            grading["instructions"] = [
                f"领围增加: +{grading['adjustments']['length']}cm",
            ]
            
        elif piece_type == "skirt_front":
            # 裙前片
            grading["adjustments"] = {
                "side_seam": round(half_diffs["hip"] * 0.4, 2),
                "waist": round(half_diffs["waist"] * 0.4, 2),
            }
            grading["instructions"] = [
                f"侧缝外移: +{grading['adjustments']['side_seam']}cm",
                f"腰围收进: +{grading['adjustments']['waist']}cm",
            ]
            
        elif piece_type == "skirt_back":
            # 裙后片
            grading["adjustments"] = {
                "side_seam": round(half_diffs["hip"] * 0.4, 2),
                "waist": round(half_diffs["waist"] * 0.4, 2),
            }
            grading["instructions"] = [
                f"侧缝外移: +{grading['adjustments']['side_seam']}cm",
                f"腰围收进: +{grading['adjustments']['waist']}cm",
            ]
            
        elif piece_type == "pants_front":
            # 裤前片
            grading["adjustments"] = {
                "hip": round(half_diffs["hip"] * 0.45, 2),
                "waist": round(half_diffs["waist"] * 0.45, 2),
                "length": round(full_diffs.get("inseam", 0), 2),
                "rise": 0.5,  # 立裆
            }
            grading["instructions"] = [
                f"臀围线外移: +{grading['adjustments']['hip']}cm",
                f"腰围线内移: +{grading['adjustments']['waist']}cm",
                f"裤长增加: +{grading['adjustments']['length']}cm",
                f"立裆加深: +{grading['adjustments']['rise']}cm",
            ]
            
        elif piece_type == "pants_back":
            # 裤后片
            grading["adjustments"] = {
                "hip": round(half_diffs["hip"] * 0.45, 2),
                "waist": round(half_diffs["waist"] * 0.45, 2),
                "length": round(full_diffs.get("inseam", 0), 2),
                "rise": 0.5,
            }
            grading["instructions"] = [
                f"臀围线外移: +{grading['adjustments']['hip']}cm",
                f"腰围线内移: +{grading['adjustments']['waist']}cm",
                f"裤长增加: +{grading['adjustments']['length']}cm",
                f"立裆加深: +{grading['adjustments']['rise']}cm",
            ]
        
        return grading
    
    def _classify_piece(self, piece_name: str) -> str:
        """根据裁片名称分类"""
        name = piece_name.lower()
        
        if any(word in name for word in ["前片", "前中", "front"]):
            return "front"
        elif any(word in name for word in ["后片", "后背", "back"]):
            return "back"
        elif any(word in name for word in ["侧片", "侧缝", "side"]):
            return "side_panel"
        elif any(word in name for word in ["袖", "sleeve"]):
            return "sleeve"
        elif any(word in name for word in ["领", "领子", "collar"]):
            return "collar"
        elif any(word in name for word in ["裙前", "skirt front"]):
            return "skirt_front"
        elif any(word in name for word in ["裙后", "skirt back"]):
            return "skirt_back"
        elif any(word in name for word in ["裤前", "前裤", "pants front"]):
            return "pants_front"
        elif any(word in name for word in ["裤后", "后裤", "pants back"]):
            return "pants_back"
        else:
            return "unknown"
    
    def _generate_summary(self, diffs: Dict, piece_gradings: List[Dict]) -> str:
        """生成放码总结"""
        lines = [
            f"📐 尺码变化: 胸围+{diffs['bust']}cm / 腰围+{diffs['waist']}cm / 臀围+{diffs['hip']}cm",
            f"📏 长度变化: 衣长+{diffs['back_length']}cm / 袖长+{diffs['sleeve']}cm",
            "",
            f"📝 共{len(piece_gradings)}个裁片需要放码:",
        ]
        for pg in piece_gradings:
            lines.append(f"  - {pg['piece_name']}: {', '.join(pg['instructions'][:2])}")
        
        lines.extend([
            "",
            "⚠️ 注意事项:",
            "1. 以上放码量不含缝份，请自行预留1cm缝份",
            "2. 建议先用便宜布料制作样衣试穿",
            "3. 袖笼和袖山弧线需要同步调整",
            "4. 根据个人体型可能需要微调",
        ])
        
        return "\n".join(lines)


def print_grading_result(result: Dict):
    """打印放码结果"""
    print(f"\n{'='*60}")
    print(f"📐 放码方案: {result['base_size']} → {result['target_size']}")
    print(f"{'='*60}\n")
    
    print("📊 尺寸变化:")
    print(f"  胸围: +{result['size_differences']['bust']}cm")
    print(f"  腰围: +{result['size_differences']['waist']}cm")
    print(f"  臀围: +{result['size_differences']['hip']}cm")
    print(f"  衣长: +{result['size_differences']['back_length']}cm")
    print(f"  袖长: +{result['size_differences']['sleeve']}cm")
    print()
    
    print("✂️ 各裁片放码:\n")
    for piece in result['pieces']:
        print(f"  【{piece['piece_name']}】")
        for instruction in piece['instructions']:
            print(f"    • {instruction}")
        print()
    
    print("⚠️ 注意事项:")
    print("  1. 以上放码量不含缝份，请自行预留1cm缝份")
    print("  2. 建议先用便宜布料制作样衣试穿")
    print("  3. 袖笼和袖山弧线需要同步调整")
    print("  4. 根据个人体型可能需要微调")
    print(f"{'='*60}\n")


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="服装放码计算器")
    parser.add_argument("base", help="基础尺码 (如: L)")
    parser.add_argument("target", help="目标尺码 (如: 2XL)")
    parser.add_argument("--pieces", "-p", nargs="+", 
                       default=["前片", "后片", "袖子"],
                       help="裁片列表")
    parser.add_argument("--gender", "-g", choices=["women", "men"],
                       default="women",
                       help="性别")
    parser.add_argument("--json", "-j", action="store_true",
                       help="输出JSON格式")
    
    args = parser.parse_args()
    
    pieces = [{"name": name} for name in args.pieces]
    
    calculator = GradingCalculator(gender=args.gender)
    result = calculator.calculate_grading(args.base, args.target, pieces)
    
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_grading_result(result)


if __name__ == "__main__":
    main()
