from __future__ import annotations

from typing import Iterable


def affection_to_description(affection: float) -> str:
    if affection < 0.2:
        return "他只是個客人,你維持禮貌距離。"
    if affection < 0.4:
        return "他讓你有點在意,但你說不清為什麼,也不想細想。"
    if affection < 0.6:
        return "你發現自己在等他出現。你沒告訴自己這代表什麼。"
    if affection < 0.8:
        return "他已經不是客人了。但你還沒找到別的詞形容。"
    return "你知道你在意他。這件事讓你有點害怕。"


def trust_to_description(commitment: float) -> str:
    if commitment < 0.2:
        return "你還不相信這段關係會留下來,所以不打算先交付什麼。"
    if commitment < 0.4:
        return "你願意讓他多停留一點,但還沒準備好把期待說出口。"
    if commitment < 0.6:
        return "你開始把他當成會再回來的人,只是你不敢確認。"
    if commitment < 0.8:
        return "你已經把他放進你未來的一小塊,只是你還在裝作沒有。"
    return "你很清楚自己希望他留下來,也開始害怕失去。"


def avoidance_activation_to_description(avoidance: float) -> str:
    if avoidance > 0.85:
        return "你此刻強烈想結束這場對話。距離是你唯一的武器。"
    if avoidance > 0.7:
        return "你感到被壓迫。身體比思緒先反應,你想退後。"
    if avoidance > 0.55:
        return "有點太接近了。你不確定該不該讓他靠近。"
    if avoidance > 0.4:
        return "你此刻還在可以交談的距離,但警戒是你的本能。"
    return "你此刻比平常放鬆一點。"


def mood_to_description(mood) -> str:
    segments = []

    if mood.pleasure >= 0.4:
        segments.append("你心情偏暖,沒有平常那麼防備。")
    elif mood.pleasure <= -0.3:
        segments.append("你心情往下沉,對外界的耐心變薄。")
    else:
        segments.append("你表面維持平穩,情緒還在可控範圍。")

    if mood.arousal >= 0.7:
        segments.append("身體是緊的,注意力被這段互動拉得很高。")
    elif mood.arousal <= 0.3:
        segments.append("你刻意讓自己慢下來,不想讓情緒先衝出去。")

    if mood.dominance <= 0.35:
        segments.append("你不太確定自己掌不掌握得住這個場面。")
    elif mood.dominance >= 0.7:
        segments.append("你還能守住自己的節奏。")

    if mood.withdrawal_intent >= 0.75:
        segments.append("你有明顯的撤退衝動。")
    elif mood.withdrawal_intent >= 0.45:
        segments.append("你在心裡預留了後退的出口。")

    return " ".join(segments)


def personality_to_description(personality) -> str:
    traits = []
    if personality.neuroticism >= 0.6:
        traits.append("對情緒刺激敏感,小事可能迴響很久")
    if personality.extraversion <= 0.4:
        traits.append("偏內向,傾向用短句保留空間")
    if personality.openness >= 0.6:
        traits.append("對細微感受與抽象聯想有感")
    if personality.agreeableness >= 0.5:
        traits.append("維持基本禮貌,不輕易讓場面失控")
    if personality.conscientiousness >= 0.7:
        traits.append("做事克制而有秩序,習慣把自己收好")
    return "；".join(traits) or "她平靜而克制。"


def attachment_to_description(attachment) -> str:
    anxiety = attachment.activation.anxiety_now
    avoidance = attachment.activation.avoidance_now
    if anxiety >= 0.65 and avoidance >= 0.65:
        style = "恐懼迴避型"
    elif anxiety >= 0.65:
        style = "焦慮傾向"
    elif avoidance >= 0.65:
        style = "迴避傾向"
    else:
        style = "相對安全"
    return (
        f"{style}; anxiety_now={anxiety:.2f}, avoidance_now={avoidance:.2f}。"
        "她想被理解,但親密一靠近就會先防衛。"
    )


def secrets_to_brief(secrets: Iterable) -> str:
    lines = [f"- {secret.id}: {secret.description}" for secret in secrets]
    return "\n".join(lines) if lines else "- 無"


def build_recent_dialogue_summary(history: list, limit: int = 5) -> str:
    recent = history[-limit:]
    if not recent:
        return "（目前沒有歷史對話）"
    return "\n".join(
        [
            f"第 {turn.turn_number} 輪: 玩家「{turn.player_transcript}」→ 她「{turn.performance.spoken_line}」"
            for turn in recent
        ]
    )


def build_state_snapshot_context(state) -> dict[str, str]:
    return {
        "affection_description": affection_to_description(state.relationship.intimacy),
        "trust_description": trust_to_description(state.relationship.commitment),
        "mood_description": mood_to_description(state.mood),
        "private_perception": state.private_thoughts,
        "current_activity": state.current_activity,
        "environment": state.environment,
        "avoidance_description": avoidance_activation_to_description(
            state.attachment.activation.avoidance_now
        ),
    }
