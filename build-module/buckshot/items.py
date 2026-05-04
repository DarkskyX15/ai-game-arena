"""
恶魔轮盘 — 道具系统

定义道具池、抽取逻辑及道具效果处理。
"""
import random
import logging
from typing import Dict, List, Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .state import Player, GameConfig

logger = logging.getLogger(__name__)

# ========== 道具定义 ==========

BASIC_ITEMS = [
    "magnifier",    # 放大镜 - 查看当前膛内子弹
    "cigarette",    # 香烟 - 恢复1点生命
    "beer",         # 啤酒 - 退出当前子弹，不消耗回合
    "handcuffs",    # 手铐 - 对手跳过下一回合
    "handsaw",      # 手锯 - 当前回合伤害翻倍
]

EXTENDED_ITEMS = [
    "burner_phone",     # 一次性手机 - 随机告知子弹位置
    "expired_medicine", # 过期药物 - 50%恢复2HP / 50%损失1HP
    "inverter",         # 逆变器 - 翻转当前子弹
    "adrenaline",       # 肾上腺素 - 偷取对手道具并使用
]

ITEM_EMOJI = {
    "magnifier": "🔍",
    "cigarette": "🚬",
    "beer": "🍺",
    "handcuffs": "🔒",
    "handsaw": "🪚",
    "burner_phone": "📱",
    "expired_medicine": "💊",
    "inverter": "🔄",
    "adrenaline": "💉",
}

ITEM_NAMES = {
    "magnifier": "放大镜",
    "cigarette": "香烟",
    "beer": "啤酒",
    "handcuffs": "手铐",
    "handsaw": "手锯",
    "burner_phone": "一次性手机",
    "expired_medicine": "过期药物",
    "inverter": "逆变器",
    "adrenaline": "肾上腺素",
}


def get_item_pool(enable_extended: bool) -> List[str]:
    """获取道具池"""
    pool = list(BASIC_ITEMS)
    if enable_extended:
        pool.extend(EXTENDED_ITEMS)
    return pool


def draw_items(enable_extended: bool, count: int, current_items: List[str], max_items: int) -> List[str]:
    """从道具池中随机抽取道具，不超过持有上限"""
    pool = get_item_pool(enable_extended)
    new_items = list(current_items)
    available = max_items - len(new_items)
    to_draw = min(count, available)
    if to_draw > 0:
        drawn = random.choices(pool, k=to_draw)
        new_items.extend(drawn)
    return new_items


def get_emoji(item_id: str) -> str:
    return ITEM_EMOJI.get(item_id, "❓")


def get_name(item_id: str) -> str:
    return ITEM_NAMES.get(item_id, item_id)


# ========== 道具效果处理 ==========


def apply_item_effect(
    item_id: str,
    user: "Player",
    opponent: "Player",
    config: "GameConfig",
    chamber,
    game,
) -> Dict[str, Any]:
    """
    应用道具效果。返回效果信息字典。
    注意：此函数修改 player 和 game 对象的状态。
    -- game 参数预留用于访问 chamber/shell_selection 等上下文 --
    """
    effect = {"type": "unknown", "used_by": user.id, "item": item_id}

    if item_id == "magnifier":
        current = chamber.current_shell
        effect = {
            "type": "reveal_shell",
            "used_by": user.id,
            "item": item_id,
            "shell_type": current,
            "message": f"当前膛内是{'实弹🔴' if current == 'live' else '空包弹⚪️'}" if current else "弹膛为空",
        }

    elif item_id == "cigarette":
        if user.hp < user.max_hp:
            user.hp = min(user.hp + 1, user.max_hp)
            effect = {
                "type": "heal",
                "used_by": user.id,
                "item": item_id,
                "heal_amount": 1,
                "hp_after": user.hp,
                "message": f"{user.nickname} 恢复1点生命({user.hp}/{user.max_hp})",
            }
        else:
            effect = {
                "type": "no_effect",
                "used_by": user.id,
                "item": item_id,
                "message": "生命值已满，无法使用香烟",
            }

    elif item_id == "beer":
        # 退出当前子弹，推进弹膛
        ejected = chamber.current_shell
        chamber.current_index += 1
        effect = {
            "type": "eject_shell",
            "used_by": user.id,
            "item": item_id,
            "ejected_shell": ejected,
            "remaining": chamber.remaining,
            "message": f"退出了一发{'实弹🔴' if ejected == 'live' else '空包弹⚪️'}，不消耗回合",
        }

    elif item_id == "handcuffs":
        if not opponent.is_cuffed:
            opponent.is_cuffed = True
            opponent.cuffed_turns_remaining = 1
            effect = {
                "type": "cuff",
                "used_by": user.id,
                "item": item_id,
                "target_id": opponent.id,
                "message": f"铐住了 {opponent.nickname}，对手将跳过下一回合",
            }
        else:
            effect = {
                "type": "no_effect",
                "used_by": user.id,
                "item": item_id,
                "message": "对手已被铐住",
            }

    elif item_id == "handsaw":
        game.state.handsaw_active = True
        effect = {
            "type": "handsaw_active",
            "used_by": user.id,
            "item": item_id,
            "message": "手锯已激活！本回合射击伤害翻倍",
        }

    elif item_id == "burner_phone":
        # 随机告知弹膛中某一发的位置和类型
        if chamber.remaining > 0:
            future_idx = chamber.current_index + random.randint(0, chamber.remaining - 1)
            if future_idx < len(chamber.shells):
                shell_type = chamber.shells[future_idx]
                position = future_idx - chamber.current_index + 1
                effect = {
                    "type": "reveal_shell",
                    "used_by": user.id,
                    "item": item_id,
                    "shell_type": shell_type,
                    "position": position,
                    "message": f"第 {position} 发是{'实弹🔴' if shell_type == 'live' else '空包弹⚪️'}",
                }
            else:
                effect = {"type": "no_effect", "used_by": user.id, "item": item_id, "message": "弹膛为空"}
        else:
            effect = {"type": "no_effect", "used_by": user.id, "item": item_id, "message": "弹膛为空"}

    elif item_id == "expired_medicine":
        if random.random() < 0.5:
            user.hp = min(user.hp + 2, user.max_hp)
            effect = {
                "type": "heal",
                "used_by": user.id,
                "item": item_id,
                "heal_amount": 2,
                "hp_after": user.hp,
                "message": f"{user.nickname} 运气好！恢复2点生命({user.hp}/{user.max_hp})",
            }
        else:
            user.hp = max(0, user.hp - 1)
            effect = {
                "type": "damage",
                "used_by": user.id,
                "item": item_id,
                "damage_amount": 1,
                "hp_after": user.hp,
                "message": f"{user.nickname} 运气差！损失1点生命({user.hp}/{user.max_hp})",
            }

    elif item_id == "inverter":
        if chamber.current_shell:
            old = chamber.current_shell
            chamber.shells[chamber.current_index] = "blank" if old == "live" else "live"
            effect = {
                "type": "invert_shell",
                "used_by": user.id,
                "item": item_id,
                "before": old,
                "after": chamber.current_shell,
                "message": f"子弹已反转: {'实弹🔴→空包弹⚪️' if old == 'live' else '空包弹⚪️→实弹🔴'}",
            }
        else:
            effect = {"type": "no_effect", "used_by": user.id, "item": item_id, "message": "弹膛为空"}

    elif item_id == "adrenaline":
        if opponent.items:
            stolen = random.choice(opponent.items)
            opponent.items.remove(stolen)
            effect = {
                "type": "steal_and_use",
                "used_by": user.id,
                "item": item_id,
                "stolen_item": stolen,
            }
            # 立即使用偷取的道具
            inner_effect = apply_item_effect(stolen, user, opponent, config, chamber, game)
            effect["inner_effect"] = inner_effect
            effect["message"] = f"偷取并使用了 {opponent.nickname} 的 {get_emoji(stolen)}{get_name(stolen)}"
        else:
            effect = {
                "type": "no_effect",
                "used_by": user.id,
                "item": item_id,
                "message": "对手没有道具",
            }

    return effect
