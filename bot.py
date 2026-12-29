import os
import asyncio
import urllib.parse
import discord
from discord.ext import commands
import google.generativeai as genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
BOT1_TOKEN = os.environ.get("BOT1_TOKEN")
BOT2_TOKEN = os.environ.get("BOT2_TOKEN")
RAKUTEN_ID = "587d75b3.7c8c448f.587d75b4.8cbf0309"

genai.configure(api_key=GEMINI_API_KEY)

def find_channel(guild, keyword):
    for ch in guild.text_channels:
        if keyword in ch.name:
            return ch
    return None

def get_valid_models():
    valid = []
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                name = m.name.replace('models/', '')
                if 'flash' in name and not any(x in name for x in ['tts', 'audio', 'image', 'exp', 'thinking']):
                    valid.append(name)
    except Exception:
        pass
    return valid if valid else ['gemini-2.5-flash', 'gemini-1.5-flash']

def generate_text(prompt):
    last_err = ""
    for model_name in get_valid_models():
        try:
            model = genai.GenerativeModel(model_name)
            res = model.generate_content(prompt, request_options={"timeout": 180})
            if res and res.text:
                return res.text
        except Exception as e:
            last_err = str(e)
            continue
    return f"❌ AI生成エラー: {last_err}"

def build_rakuten_link_block(topic):
    encoded_topic = urllib.parse.quote(topic)
    search_url = "https://" + "search.rakuten.co.jp/search/mall/" + encoded_topic + "/"
    encoded_search_url = urllib.parse.quote(search_url, safe='')
    rakuten_aff_url = "https://" + "hb.afl.rakuten.co.jp/hgc/" + RAKUTEN_ID + "/?pc=" + encoded_search_url + "&m=" + encoded_search_url
    return f"\n▼ **楽天市場で最安値・ポイント還元をチェックする**\n[楽天市場で「{topic}」の在庫・価格を見る]({rakuten_aff_url})\n"

async def send_long_message(channel, text):
    chunks = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > 1850:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)
    for chunk in chunks:
        await channel.send(chunk)
        await asyncio.sleep(1)

intents1 = discord.Intents.default()
intents1.message_content = True
bot1 = commands.Bot(command_prefix="!", intents=intents1)

intents2 = discord.Intents.default()
intents2.message_content = True
bot2 = commands.Bot(command_prefix="$", intents=intents2)

async def generate_and_post_article(guild, genre_key, channel_keyword, topic, used_products):
    if topic in used_products:
        return

    target_channel = find_channel(guild, channel_keyword)
    log_channel = find_channel(guild, "商品決定_ログ")
    bl_channel = find_channel(guild, "既出商品_ブラックリスト")

    if not target_channel:
        return

    used_products.add(topic)
    if log_channel:
        await log_channel.send(f"【決定商品】 {topic}\n・自動配信先: #{target_channel.name}")
    if bl_channel:
        await bl_channel.send(f"【ブラックリスト登録】 {topic}")

    link_text = build_rakuten_link_block(topic)

    if genre_key == "美容":
        persona_intro = "あなたは美容・コスメ・セルフケアの優秀なリサーチャーです。肌や髪の悩みに深く寄り添いつつ、しゃけ式の軽快で読みやすい敬体（〜です、〜ます、〜ですよね）で執筆してください。"
    elif genre_key == "サブスク":
        persona_intro = "あなたはコスパ・タイパ重視のサービス・サブスクリサーチャーです。節約や時短の悩みに共感しつつ、しゃけ式の軽快で読みやすい敬体（〜です、〜ます、〜ですよね）で執筆してください。"
    else:
        persona_intro = "あなたはガジェット・便利グッズリサーチャー「しゃけ」です。読者の日常の「地味にめんどくさい」に共感し、軽快で親しみやすい敬体（〜です、〜ます、〜ですよね）で執筆してください。"

    prompt = f"""
{persona_intro}

【最重要・コンプライアンス厳守ルール】
1. 執筆者は商品を購入・使用していないため、「実際に買ってみた」「使ってみた感想」「手元に届いた」といった実体験を装う嘘の表現は【絶対禁止】。
2. 必ず「スペックや実際の購入者の口コミを徹底リサーチした結果」「利用者の評判では〜」「注目されているポイントは〜」という客観的なリサーチ・解説スタンスで書くこと。
3. 「〜だぜ」のような変なキャラ作りや、「〜である」「〜と言えよう」のような堅苦しい論文調は禁止。
4. スマホでサクサク読めるよう、1〜2文ごとに必ず1行の空白（改行）を入れること。

【対象商品】
{topic}

【絶対厳守のしゃけ式4部構成（このままnoteにコピペできる完成形で出力すること）】

# 【ズボラ歓喜】や【超コスパ】などを冒頭につけた魅力的なタイトル（例：【超コスパ】〇〇が日常に役立ちすぎる）

（冒頭導入：読者が日常で感じる「地味にめんどくさい悩み」を「〇〇って地味に面倒ですよね……」と2つ挙げ、それを解決する注目アイテムとして「{topic}」を紹介する）

## {topic}が日常をラクにする3つの魅力

### ① （1つ目の魅力キャッチコピー）
（口コミや機能に基づく解説を2〜3文、適度に空行を入れて書く）

### ② （2つ目の魅力キャッチコピー）
（口コミや機能に基づく解説を2〜3文、適度に空行を入れて書く）

### ③ （3つ目の魅力キャッチコピー）
（口コミや機能に基づく解説を2〜3文、適度に空行を入れて書く）

[INSERT_LINK_HERE]

## 口コミ・スペック徹底分析（メリット・注意点）

**ここが高評価！**
・（購入者の評判で特に評価が高いポイント1つ目）
・（購入者の評判で特に評価が高いポイント2つ目）

**ここは注意が必要？**
・（購入前に確認すべき弱点や注意点1つ目と、その割り切り方・対策）
・（購入前に確認すべき弱点や注意点2つ目と、その割り切り方・対策）

## まとめ：〇〇な人には間違いなくチェックしてほしいアイテム

（導入のまとめ1文）

・（おすすめな人1）
・（おすすめな人2）
・（おすすめな人3）

気になる方はぜひ詳細をチェックしてみてください！
"""
    raw_article = generate_text(prompt)
    if "[INSERT_LINK_HERE]" in raw_article:
        article = raw_article.replace("[INSERT_LINK_HERE]", link_text)
    else:
        article = raw_article + "\n" + link_text

    await target_channel.send(f"🌅 **【自動納品完了】本日の「{topic}」記事です（しゃけ式・noteコピペ用）**")
    await send_long_message(target_channel, article)

@bot1.event
async def on_ready():
    print(f'✅ 1号機起動完了: {bot1.user.name}')
    await asyncio.sleep(5)

    for guild in bot1.guilds:
        trend_channel = find_channel(guild, "grok_xトレンド検知") or find_channel(guild, "トレンド") or guild.text_channels[0]
        log_channel = find_channel(guild, "商品決定_ログ")
        bl_channel = find_channel(guild, "既出商品_ブラックリスト")

        used_products = set()
        for ch in [log_channel, bl_channel]:
            if ch:
                async for msg in ch.history(limit=200):
                    for line in msg.content.splitlines():
                        for prefix in ["【決定商品】", "【ブラックリスト登録】"]:
                            if prefix in line:
                                prod = line.split(prefix)[-1].strip()
                                if prod:
                                    used_products.add(prod)

        exclude_list = list(used_products)[-30:]
        exclude_str = "、".join(exclude_list) if exclude_list else "なし"

        writer_ch = trend_channel
        if bot2.is_ready():
            b2_guild = discord.utils.get(bot2.guilds, id=guild.id)
            if b2_guild:
                writer_ch = find_channel(b2_guild, "grok_xトレンド検知") or find_channel(b2_guild, "トレンド") or trend_channel

        await writer_ch.send("🤖 **【全自動パイプライン起動】** トレンドを検索し、そのまましゃけ式で3部屋へ記事を自動納品します...")

        prompt = f"""
現在SNS（X）や楽天市場で話題になっている「ガジェット」「美容・コスメ」「サブスク・便利サービス」の3ジャンルから、アフィリエイト成約率が高いおすすめ商品を【各ジャンル1つずつ（合計3つ）】ピックアップしてください。
※ただし、以下の既出商品は【絶対に除外】して新しい商品を選んでください：{exclude_str}

【厳守フォーマット（1文字も変えないこと）】
【ガジェット】 具体的な商品名1
・バズっている理由とSNSのリアルな口コミ要約（2行以内）

【美容】 具体的な商品名2
・バズっている理由とSNSのリアルな口コミ要約（2行以内）

【サブスク】 具体的なサービス・商品名3
・バズっている理由とSNSのリアルな口コミ要約（2行以内）
"""
        trend_result = generate_text(prompt)
        await send_long_message(writer_ch, trend_result)

        mapping = {
            "【ガジェット】": ("ガジェット", "ガジェット_記事下書き"),
            "【美容】": ("美容", "美容_記事下書き"),
            "【サブスク】": ("サブスク", "サブスク_記事下書き")
        }

        for line in trend_result.splitlines():
            clean_line = line.replace("**", "").strip()
            for tag, (genre_key, ch_keyword) in mapping.items():
                if tag in clean_line:
                    topic = clean_line.split(tag)[-1].strip()
                    if topic:
                        await generate_and_post_article(guild, genre_key, ch_keyword, topic, used_products)
                        await asyncio.sleep(5)

    await asyncio.sleep(3)
    await bot1.close()
    if not bot2.is_closed():
        await bot2.close()

async def safe_start_bot2():
    if not BOT2_TOKEN:
        return
    try:
        await bot2.start(BOT2_TOKEN)
    except Exception as e:
        print(f"⚠️ 2号機スキップ（1号機のみで続行します）: {e}")

async def main():
    asyncio.create_task(safe_start_bot2())
    await bot1.start(BOT1_TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
