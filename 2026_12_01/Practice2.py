import streamlit as st

st.set_page_config(
    page_title="角色對戰與物件導向｜Python 練習",
    page_icon=":material/swords:",
    layout="wide",
    initial_sidebar_state="expanded",
)

with st.sidebar:
    st.title("Python 冒險課", icon=":material/auto_awesome:")
    st.caption("OBJECT-ORIENTED ADVENTURE")
    st.badge("Practice 01", icon=":material/school:", color="violet")

    st.space("large")
    st.markdown("#### 冒險路線")
    st.markdown(":material/data_object:　從字典開始")
    st.markdown(":material/developer_board:　建立 Hero 類別")
    st.markdown(":material/extension:　探索屬性與方法")
    st.markdown(":material/shield:　職業繼承")

    st.space("large")
    with st.container(border=True):
        st.caption("本課任務")
        st.markdown("**把角色資料變成可互動的物件**")
        st.caption("從一次攻擊開始，逐步打造戰士與法師。")

st.badge("PYTHON OOP　/　角色對戰", color="violet")
st.title("打造你的冒險角色", icon=":material/swords:")
st.markdown("用一場角色對戰，認識類別、物件、方法與繼承。")

st.space("medium")

intro_column, concept_column = st.columns([1.5, 1], gap="large")

with intro_column:
    with st.container(border=True):
        st.caption("OBJECT-ORIENTED PROGRAMMING")
        st.subheader("讓資料和行為住在一起")
        st.markdown(
            "角色有名字、血量和攻擊力，也會攻擊、治療與施放技能。"
            "物件導向的做法，是把這些資料和行為整理成一個個角色物件。"
        )
        st.space("small")
        st.badge("角色資料", icon=":material/badge:", color="blue")
        st.badge("角色行為", icon=":material/bolt:", color="orange")

with concept_column:
    with st.container(border=True):
        st.caption("本課核心")
        st.markdown("### 類別是設計圖，物件是角色本人")
        st.caption("Hero 類別定義共通規則，再建立亞瑟、史萊姆或梅林等角色。")

st.space("large")
st.subheader("冒險者登場", icon=":material/groups:")
st.caption("以下角色與數值取自筆記本中的對戰範例。")

hero_columns = st.columns(3)
heroes = (
    ("亞瑟", "戰士", 150, 20, ":material/shield:"),
    ("梅林", "法師", 80, 10, ":material/auto_awesome:"),
    ("暗黑龍", "魔王", 200, 25, ":material/pest_control:"),
)

for column, (name, role, hp, attack_power, icon) in zip(hero_columns, heroes):
    with column:
        with st.container(border=True):
            st.markdown(f"#### {icon} {name}")
            st.badge(role, color="blue" if role != "魔王" else "red")
            st.metric("生命值 HP", hp)
            st.caption(f"攻擊力　{attack_power}")

st.space("large")

tab_dictionary, tab_class, tab_instance, tab_inheritance = st.tabs(
    ["01　字典與函式", "02　Hero 類別", "03　物件與類別屬性", "04　職業繼承"]
)

with tab_dictionary:
    st.subheader("先用字典記錄角色", icon=":material/data_object:")
    st.markdown(
        "傳統寫法把角色資料放進字典，再用獨立函式操作。角色一多，"
        "資料和函式就容易散落各處。"
    )
    code_column, output_column = st.columns([1.3, 1], gap="medium")
    with code_column:
        st.code(
            '''hero1 = {"name": "亞瑟", "hp": 120, "attack": 20}
hero2 = {"name": "史萊姆", "hp": 50, "attack": 8}

def attack(attacker, target):
    target["hp"] = max(0, target["hp"] - attacker["attack"])
    print(f"{attacker['name']} 攻擊 {target['name']}！")
    print(f"{target['name']} 剩餘 HP: {target['hp']}")

attack(hero1, hero2)''',
            language="python",
        )
    with output_column:
        with st.container(border=True):
            st.markdown("#### 執行結果")
            st.code(
                "【亞瑟】HP: 120｜攻擊力: 20\n"
                "亞瑟 攻擊 史萊姆！史萊姆 剩餘 HP: 30",
                language="text",
            )
            st.caption("亞瑟造成 20 點傷害，史萊姆的 HP 從 50 降到 30。")

with tab_class:
    st.subheader("用 Hero 類別收納角色能力", icon=":material/developer_board:")
    st.markdown(
        "類別定義角色共通的屬性與方法；建立物件時，"
        "每位角色就能使用同一套規則。"
    )
    code_column, notes_column = st.columns([1.4, 1], gap="medium")
    with code_column:
        st.code(
            '''class Hero:
    def __init__(self, name, hp=100, attack_power=15):
        self.name = name
        self.hp = hp
        self.attack_power = attack_power

    def attack(self, target):
        target.hp = max(0, target.hp - self.attack_power)
        print(f"{self.name} 攻擊了 {target.name}！")

    def heal(self, amount):
        self.hp += amount

arthur = Hero("亞瑟", hp=120, attack_power=25)
slime = Hero("史萊姆", hp=40, attack_power=5)
arthur.attack(slime)''',
            language="python",
        )
    with notes_column:
        with st.container(border=True):
            st.markdown("#### 設計圖與角色")
            st.markdown("**`Hero` 類別**　定義名字、HP、攻擊力與行為。")
            st.markdown("**`arthur` 物件**　依照類別建立的實際角色。")
            st.markdown("**`self`**　指向目前正在執行方法的角色。")
            st.markdown("**`target`**　傳入方法、作為攻擊目標的角色。")
        with st.expander("為什麼使用 `max(0, ...)`？", icon=":material/lightbulb:"):
            st.markdown("確保 HP 最低只會到 0，不會因為傷害過高而變成負數。")

with tab_instance:
    st.subheader("物件各有屬性，也能共用類別資料", icon=":material/tune:")
    st.markdown(
        "`__init__` 在建立物件時設定初始狀態；`__str__` 決定 "
        "`print(物件)` 時呈現的文字。類別屬性則由全體角色共用。"
    )
    object_column, class_column = st.columns(2, gap="medium")
    with object_column:
        with st.container(border=True):
            st.markdown("#### 初始化與友善顯示")
            st.code(
                '''class Hero:
    def __init__(self, name, hp=100, attack_power=15):
        self.name = name
        self.hp = hp
        self.attack_power = attack_power

    def __str__(self):
        return f"{self.name} HP:{self.hp} 攻擊力:{self.attack_power}"

hero = Hero("亞瑟", hp=120, attack_power=25)
print(hero)''',
                language="python",
            )
            st.caption("輸出：亞瑟 HP:120 攻擊力:25")
    with class_column:
        with st.container(border=True):
            st.markdown("#### 全體角色共用的類別屬性")
            st.code(
                '''class Hero:
    game_world = "艾爾登大陸"
    total_heroes = 0

    def __init__(self, name):
        self.name = name
        Hero.total_heroes += 1

arthur = Hero("亞瑟")
merlin = Hero("梅林")
print(Hero.total_heroes)  # 2''',
                language="python",
            )
            st.caption("`name` 屬於各自物件；`game_world` 與角色總數由類別共享。")

with tab_inheritance:
    st.subheader("從 Hero 延伸出不同職業", icon=":material/extension:")
    st.markdown(
        "戰士和法師繼承 `Hero` 的基本能力，再加入自己的特色。"
        "子類別透過 `super()` 呼叫父類別的初始化方法。"
    )
    code_column, role_column = st.columns([1.4, 1], gap="medium")
    with code_column:
        st.code(
            '''class Warrior(Hero):
    def __init__(self, name, hp=150, attack_power=20, armor=10):
        super().__init__(name, hp, attack_power)
        self.armor = armor

    def shield_bash(self, target):
        damage = self.attack_power + self.armor
        target.hp = max(0, target.hp - damage)


class Mage(Hero):
    def __init__(self, name, hp=80, attack_power=10, mp=50):
        super().__init__(name, hp, attack_power)
        self.mp = mp

    def cast_fireball(self, target):
        if self.mp < 20:
            print(f"{self.name} 魔力不足，無法施放火球術！")
            return
        self.mp -= 20
        target.hp = max(0, target.hp - 35)''',
            language="python",
        )
    with role_column:
        with st.container(border=True):
            st.markdown("#### 職業技能")
            st.markdown("**戰士・亞瑟**")
            st.caption("盾擊傷害 = 攻擊力 20 + 護甲 10")
            st.progress(0.85, text="盾擊後・暗黑龍 HP：170 / 200")
            st.markdown("**法師・梅林**")
            st.caption("火球術消耗 20 MP，造成 35 點傷害")
            st.progress(0.675, text="火球術後・暗黑龍 HP：135 / 200")

    with st.expander("查看筆記本中的完整戰鬥結果", icon=":material/receipt_long:"):
        st.code(
            "【亞瑟】HP: 150｜攻擊力: 20\n"
            "亞瑟 使出盾擊衝撞 暗黑龍 (造成 30 點傷害)，對方剩餘 HP: 170\n"
            "梅林 對 暗黑龍 施放火球術 (造成 35 點傷害，剩餘 MP: 30)，"
            "對方剩餘 HP: 135\n"
            "亞瑟 回復了 20 點 HP，目前 HP: 170",
            language="text",
        )

st.space("medium")
st.info(
    "試著新增一種職業，繼承 `Hero`，再替它設計一個專屬技能。",
    title="冒險者挑戰",
    icon=":material/emoji_events:",
)
st.caption("Python 冒險課　·　從物件出發，打造自己的角色世界")
