"""생년월일시 -> 사주팔자 계산 (lunar-python 기반, 결과는 한글로 변환)"""
from datetime import date, datetime, timedelta
from lunar_python import Solar
from lunar_python.util import LunarUtil
from korean_lunar_calendar import KoreanLunarCalendar

GAN = dict(zip("甲乙丙丁戊己庚辛壬癸", "갑을병정무기경신임계"))
ZHI = dict(zip("子丑寅卯辰巳午未申酉戌亥", "자축인묘진사오미신유술해"))
WUXING = dict(zip("金木水火土", "금목수화토"))
SHISHEN = {
    "比肩": "비견", "劫财": "겁재", "食神": "식신", "伤官": "상관",
    "偏财": "편재", "正财": "정재", "七杀": "편관", "正官": "정관",
    "偏印": "편인", "正印": "정인", "日主": "일간(나)",
}
GAN_WX = dict(zip("甲乙丙丁戊己庚辛壬癸", "목목화화토토금금수수"))
ZHI_WX = dict(zip("子丑寅卯辰巳午未申酉戌亥", "수토목목토화화토금금토수"))

# 일간 오행 기준 관계 (상생: 목>화>토>금>수>목)
CYCLE = "목화토금수"


def wx_relation(me: str) -> dict:
    i = CYCLE.index(me)
    return {
        CYCLE[i]: "나와 같음(비겁) - 나를 거듦",
        CYCLE[(i + 1) % 5]: "내가 생함(식상) - 내 힘을 빼서 표현함",
        CYCLE[(i + 2) % 5]: "내가 극함(재성) - 내가 다스리는 재물",
        CYCLE[(i + 3) % 5]: "나를 극함(관성) - 나를 누르고 다스림",
        CYCLE[(i + 4) % 5]: "나를 생함(인성) - 나를 돕고 키움",
    }


# 한국 서머타임 (1987~88년만 처리, 1948~60년은 생략)
DST = [
    (datetime(1987, 5, 10, 2), datetime(1987, 10, 11, 3)),
    (datetime(1988, 5, 8, 2), datetime(1988, 10, 9, 3)),
]


def ganzhi_kr(gz: str) -> str:
    """'戊午' -> '무오(戊午)'"""
    return f"{GAN[gz[0]]}{ZHI[gz[1]]}({gz})"


def lunar_to_solar(y, m, d, leap=False):
    cal = KoreanLunarCalendar()
    if not cal.setLunarDate(y, m, d, leap):
        raise ValueError("존재하지 않는 음력 날짜입니다.")
    return tuple(map(int, cal.SolarIsoFormat().split("-")))


def calc_saju(year, month, day, hour=None, minute=0,
              lunar=False, leap=False, male=True, solar_time=True):
    """hour=None 이면 시주 없이 계산. solar_time=True 면 서울 기준 -30분 보정."""
    if lunar:
        year, month, day = lunar_to_solar(year, month, day, leap)

    dt = datetime(year, month, day, 12 if hour is None else hour, minute)
    if hour is not None:
        if any(s <= dt < e for s, e in DST):
            dt -= timedelta(hours=1)
        if solar_time:
            dt -= timedelta(minutes=30)

    ec = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0) \
        .getLunar().getEightChar()

    pillars = {
        "년주": (ec.getYear(), ec.getYearShiShenGan(), ec.getYearShiShenZhi()),
        "월주": (ec.getMonth(), ec.getMonthShiShenGan(), ec.getMonthShiShenZhi()),
        "일주": (ec.getDay(), ec.getDayShiShenGan(), ec.getDayShiShenZhi()),
    }
    if hour is not None:
        pillars["시주"] = (ec.getTime(), ec.getTimeShiShenGan(), ec.getTimeShiShenZhi())

    count = {k: 0 for k in "목화토금수"}
    result = {}
    for name, (gz, ss_gan, ss_zhi) in pillars.items():
        count[GAN_WX[gz[0]]] += 1
        count[ZHI_WX[gz[1]]] += 1
        result[name] = {
            "간지": ganzhi_kr(gz),
            "천간십신": SHISHEN.get(ss_gan, ss_gan),
            "지장간십신": [SHISHEN.get(s, s) for s in ss_zhi],
        }

    day_gan = ec.getDayGan()
    daeun = [
        {"시작나이": d.getStartAge(), "간지": ganzhi_kr(d.getGanZhi())}
        for d in ec.getYun(1 if male else 0).getDaYun() if d.getGanZhi()
    ][:8]

    # 올해 세운 + 현재 대운 (나이는 연도 차이로 계산한 대략값)
    today = date.today()
    year_gz = Solar.fromYmd(today.year, today.month, today.day).getLunar().getEightChar().getYear()
    age = today.year - year
    now = next((d.getGanZhi() for d in reversed(ec.getYun(1 if male else 0).getDaYun())
                if d.getGanZhi() and d.getStartAge() <= age), None)
    rel = wx_relation(GAN_WX[day_gan])

    def describe(label, gz):
        """'올해 세운 병오(丙午): 천간 병(화)=정관 [나를 극함...], 지지 오(화) [나를 극함...]'"""
        ss = SHISHEN.get(LunarUtil.SHI_SHEN.get(day_gan + gz[0]), "")
        g, z = GAN_WX[gz[0]], ZHI_WX[gz[1]]
        return (f"{label} {ganzhi_kr(gz)}: 천간 {GAN[gz[0]]}({g}) = {ss}, {rel[g]} / "
                f"지지 {ZHI[gz[1]]}({z}), {rel[z]}")

    sewoon = {
        "오늘": today.isoformat(),
        "나이(대략)": age,
        "올해 세운": ganzhi_kr(year_gz),
        "세운 천간십신": SHISHEN.get(LunarUtil.SHI_SHEN.get(day_gan + year_gz[0]), ""),
        "현재 대운": ganzhi_kr(now) if now else "대운 시작 전",
        "대운 천간십신": SHISHEN.get(LunarUtil.SHI_SHEN.get(day_gan + now[0]), "") if now else "",
        "해설": [describe("올해 세운", year_gz)] + ([describe("현재 대운", now)] if now else []),
    }

    return {
        "입력(양력)": f"{year}-{month:02d}-{day:02d} "
                     + ("시간 모름" if hour is None else f"{hour:02d}:{minute:02d}"),
        "계산에 쓴 시각": dt.strftime("%Y-%m-%d %H:%M") if hour is not None else "시주 제외",
        "성별": "남" if male else "여",
        "일간": f"{GAN[day_gan]}({day_gan}) - {GAN_WX[day_gan]}",
        "사주": result,
        "오행개수": count,
        "일간기준 오행관계": wx_relation(GAN_WX[day_gan]),
        "대운": daeun,
        "현재운": sewoon,
    }


if __name__ == "__main__":
    import json, sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(calc_saju(2000, 1, 1, 12, 30), ensure_ascii=False, indent=2))
