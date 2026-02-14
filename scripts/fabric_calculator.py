#!/usr/bin/env python3
"""
布料用量计算器
根据纸样裁片计算所需布料
"""
import math
from typing import List, Dict


def calculate_fabric_needed(pieces: List[Dict], fabric_width: int, 
                           pattern_repeat: int = 0) -> Dict:
    """
    计算所需布料
    
    Args:
        pieces: 裁片列表，每项包含width, length, fold, count
        fabric_width: 布料幅宽(cm)
        pattern_repeat: 图案循环长度(cm)，0表示无图案
    
    Returns:
        计算结果
    """
    
    # 简化计算：假设所有裁片都沿直丝方向
    total_length = 0
    pieces_info = []
    
    for piece in pieces:
        name = piece.get("name", "未知")
        piece_width = piece.get("width", 0)
        piece_length = piece.get("length", 0)
        fold = piece.get("fold", False)  # 是否对折裁
        count = piece.get("count", 1)  # 需要几片
        grainline = piece.get("grainline", "直丝")
        
        # 检查幅宽是否足够
        if fold:
            needed_width = piece_width * 2
        else:
            needed_width = piece_width
        
        if needed_width > fabric_width:
            pieces_info.append({
                "name": name,
                "status": "⚠️ 幅宽不足",
                "needed_width": needed_width,
                "fabric_width": fabric_width
            })
            continue
        
        # 计算长度（考虑图案循环）
        if pattern_repeat > 0 and grainline == "直丝":
            # 需要考虑对花
            adjusted_length = math.ceil(piece_length / pattern_repeat) * pattern_repeat
        else:
            adjusted_length = piece_length
        
        # 如果是斜丝，需要额外布料
        if grainline == "斜丝":
            adjusted_length *= 1.4  # 斜丝耗料约多40%
        
        piece_total = adjusted_length * count
        total_length += piece_total
        
        pieces_info.append({
            "name": name,
            "count": count,
            "single_length": adjusted_length,
            "total_length": piece_total,
            "grainline": grainline,
            "layout": "对折裁" if fold else "单片"
        })
    
    # 加上损耗和余量（通常10-15%）
    wastage = total_length * 0.15
    final_length = total_length + wastage
    
    # 转换为米
    final_meters = final_length / 100
    
    return {
        "fabric_width": fabric_width,
        "pattern_repeat": pattern_repeat,
        "pieces": pieces_info,
        "total_length_cm": round(total_length, 1),
        "wastage_cm": round(wastage, 1),
        "final_length_cm": round(final_length, 1),
        "final_length_m": round(final_meters, 2),
        "suggested_purchase": f"建议购买: {math.ceil(final_meters * 2) / 2}米"  # 向上取整到0.5米
    }


def layout_suggestion(pieces: List[Dict], fabric_width: int) -> List[Dict]:
    """
    提供排料建议
    
    返回排料方案列表
    """
    suggestions = []
    
    # 按长度排序
    sorted_pieces = sorted(pieces, key=lambda x: x.get("length", 0), reverse=True)
    
    # 简单排料建议
    suggestions.append({
        "name": "基础排料方案",
        "description": "按长度从长到短依次排料",
        "steps": [f"{p.get('name')}: {p.get('length')}cm" for p in sorted_pieces],
        "tip": "注意图案方向和对花"
    })
    
    # 如果有袖子，建议对称排
    sleeve_pieces = [p for p in pieces if "袖" in p.get("name", "")]
    if len(sleeve_pieces) >= 2:
        suggestions.append({
            "name": "袖子对称排料",
            "description": "将左右袖对称排布，节省布料",
            "tip": "适用于窄幅有方向性图案的布料"
        })
    
    return suggestions


def check_nap_direction(pieces: List[Dict], fabric_type: str) -> Dict:
    """
    检查布丝方向要求
    
    Args:
        pieces: 裁片列表
        fabric_type: 布料类型
    """
    nap_fabrics = ["丝绒", "灯芯绒", "麂皮绒", "起绒布", "顺毛呢"]
    has_nap = any(nap in fabric_type for nap in nap_fabrics)
    
    warnings = []
    
    if has_nap:
        warnings.append(f"⚠️ {fabric_type} 有方向性，所有裁片必须同向排布")
        warnings.append("⚠️ 建议额外购买10-15%布料以应对方向限制")
        
        for piece in pieces:
            if piece.get("grainline") == "斜丝":
                warnings.append(f"⚠️ {piece.get('name')} 为斜丝，在有方向性布料上效果会改变")
    
    return {
        "has_nap": has_nap,
        "warnings": warnings,
        "additional_fabric": "+15%" if has_nap else "0%"
    }


# 常见服装推荐用量表
GARMENT_FABRIC_GUIDE = {
    "上衣": {
        "幅宽110cm": "1.5-2.0米",
        "幅宽140cm": "1.2-1.5米",
        "备注": "根据长度和袖型调整"
    },
    "连衣裙": {
        "幅宽110cm": "2.5-3.5米",
        "幅宽140cm": "2.0-2.8米",
        "备注": "裙摆越大用料越多"
    },
    "半身裙": {
        "幅宽110cm": "1.5-2.5米",
        "幅宽140cm": "1.2-1.8米",
        "备注": "A字裙比直筒裙用料多"
    },
    "裤子": {
        "幅宽110cm": "1.5-2.0米",
        "幅宽140cm": "1.2-1.5米",
        "备注": "阔腿裤比紧身裤用料多"
    },
    "外套": {
        "幅宽110cm": "2.0-3.0米",
        "幅宽140cm": "1.5-2.2米",
        "备注": "长款比短款多0.5米"
    }
}


if __name__ == "__main__":
    # 测试用例
    test_pieces = [
        {"name": "前片", "width": 50, "length": 70, "fold": False, "count": 1, "grainline": "直丝"},
        {"name": "后片", "width": 45, "length": 70, "fold": False, "count": 1, "grainline": "直丝"},
        {"name": "袖子", "width": 40, "length": 60, "fold": False, "count": 2, "grainline": "直丝"},
    ]
    
    result = calculate_fabric_needed(test_pieces, fabric_width=140)
    print("\n布料用量计算:")
    print(f"所需布料: {result['final_length_m']}米")
    print(f"{result['suggested_purchase']}\n")
    
    print("各裁片详情:")
    for p in result['pieces']:
        print(f"  {p['name']}: {p['total_length']}cm ({p['layout']})")
