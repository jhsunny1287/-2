import os
import re
import zipfile
import numpy as np
import pandas as pd

MAPO_DONGS = {
    "공덕동": 115, "아현동": 110, "도화동": 105, "용강동": 110, "토정동": 100,
    "마포동": 105, "대흥동": 95, "염리동": 105, "노고산동": 88, "신수동": 92,
    "현석동": 98, "구수동": 90, "창전동": 92, "상수동": 95, "하중동": 95,
    "신정동": 90, "당인동": 90, "서교동": 105, "동교동": 102, "합정동": 108,
    "망원동": 85, "연남동": 96, "성산동": 82, "중동": 80, "상암동": 100,
    "신공덕동": 108,
}

DONG_COORDS = {
    "공덕동": (37.5445, 126.9515), "아현동": (37.5540, 126.9565), "도화동": (37.5415, 126.9465),
    "용강동": (37.5410, 126.9410), "토정동": (37.5395, 126.9390), "마포동": (37.5385, 126.9445),
    "대흥동": (37.5495, 126.9430), "염리동": (37.5485, 126.9475), "노고산동": (37.5545, 126.9370),
    "신수동": (37.5475, 126.9345), "현석동": (37.5445, 126.9325), "구수동": (37.5465, 126.9315),
    "창전동": (37.5495, 126.9295), "상수동": (37.5475, 126.9225), "하중동": (37.5450, 126.9275),
    "신정동": (37.5460, 126.9300), "당인동": (37.5440, 126.9185), "서교동": (37.5535, 126.9210),
    "동교동": (37.5585, 126.9245), "합정동": (37.5490, 126.9135), "망원동": (37.5565, 126.9055),
    "연남동": (37.5625, 126.9255), "성산동": (37.5645, 126.9085), "중동": (37.5685, 126.9125),
    "상암동": (37.5785, 126.8915), "신공덕동": (37.5455, 126.9565),
}


class MapoDataProcessor:
    def __init__(self, base_dir: str = "."):
        self.base_dir = base_dir
        self._prepare_dir()

    def _prepare_dir(self):
        for root, _, files in os.walk(self.base_dir):
            if any(f.endswith(".csv") for f in files):
                return
        zip_path = os.path.join(self.base_dir, "마포구 편의시설.zip")
        if os.path.exists(zip_path):
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(os.path.join(self.base_dir, "extracted_data"))

    def _find_file(self, keyword: str) -> str:
        for root, _, files in os.walk(self.base_dir):
            for fname in files:
                if keyword in fname and fname.endswith(".csv"):
                    return os.path.join(root, fname)
        raise FileNotFoundError(f"'{keyword}' 관련 CSV 파일을 찾을 수 없습니다.")

    def _read_csv_safe(self, path: str) -> pd.DataFrame:
        for enc in ("cp949", "utf-8-sig", "euc-kr"):
            try:
                return pd.read_csv(path, encoding=enc)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"인코딩을 읽을 수 없습니다: {path}")

    @staticmethod
    def normalize_dong(text):
        if pd.isna(text):
            return None
        for cand in re.findall(r"([가-힣]+)[0-9]?동", str(text)):
            dong = cand + "동"
            if dong in MAPO_DONGS:
                return dong
        return None

    @staticmethod
    def _nearest_dong(lat, lon):
        if pd.isna(lat) or pd.isna(lon):
            return None
        dongs = list(DONG_COORDS.keys())
        coords = np.array(list(DONG_COORDS.values()), dtype=float)
        target = np.array([float(lat), float(lon)], dtype=float)
        return dongs[int(np.argmin(np.linalg.norm(coords - target, axis=1)))]

    def load_and_aggregate(self) -> pd.DataFrame:
        df_store = self._read_csv_safe(self._find_file("대규모점포"))
        df_store = df_store[df_store["영업상태명"].astype(str).str.contains("영업", na=False)]
        df_store["동"] = df_store["지번주소"].apply(self.normalize_dong).fillna(
            df_store["도로명주소"].apply(self.normalize_dong)
        )
        s_store = df_store.dropna(subset=["동"]).groupby("동").size().rename("대규모점포")

        df_acad = self._read_csv_safe(self._find_file("학원"))
        df_acad = df_acad[df_acad["등록상태명"] == "개원"]
        df_acad["동"] = df_acad["도로명상세주소"].apply(self.normalize_dong).fillna(
            df_acad["도로명주소"].apply(self.normalize_dong)
        )
        s_acad = df_acad.dropna(subset=["동"]).groupby("동").size().rename("학원교습소")

        df_school = self._read_csv_safe(self._find_file("학교"))
        df_school["동"] = df_school.apply(lambda r: self._nearest_dong(r.get("위도"), r.get("경도")), axis=1)
        s_school = df_school.dropna(subset=["동"]).groupby("동").size().rename("학교")

        df_park = self._read_csv_safe(self._find_file("체육시설"))
        df_park["동"] = df_park["동명"].apply(self.normalize_dong)
        s_park = df_park.dropna(subset=["동"]).groupby("동").size().rename("공원체육시설")

        welfare_path = self._find_file("사회복지시설")
        rows = []
        with open(welfare_path, encoding="cp949") as f:
            header = f.readline().strip().split(",")
            for line in f:
                parts = line.rstrip("\r\n").split(",")
                if len(parts) > 13:
                    extra = len(parts) - 13
                    parts = parts[:8] + [",".join(parts[8 : 9 + extra])] + parts[9 + extra :]
                rows.append(parts[:13])
        df_welfare = pd.DataFrame(rows, columns=header)
        df_welfare["동"] = df_welfare["시설주소"].apply(self.normalize_dong)
        s_welfare = df_welfare.dropna(subset=["동"]).groupby("동").size().rename("사회복지시설")

        df = pd.DataFrame({"동": list(MAPO_DONGS.keys())})
        df["기준월주거비(만원)"] = df["동"].map(MAPO_DONGS)
        for s in (s_store, s_acad, s_school, s_park, s_welfare):
            df = df.merge(s, on="동", how="left")

        cols = ["대규모점포", "학원교습소", "학교", "공원체육시설", "사회복지시설"]
        df[cols] = df[cols].fillna(0).astype(int)
        df["교육인프라(환산)"] = df["학교"] * 15 + df["학원교습소"]
        return df


class QualityOfLifeAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.norm_df = self._normalize(df)

    @staticmethod
    def _normalize(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        pairs = {
            "쇼핑점수": "대규모점포",
            "교육점수": "교육인프라(환산)",
            "여가점수": "공원체육시설",
            "복지점수": "사회복지시설",
        }
        for dst, src in pairs.items():
            arr = out[src].to_numpy(dtype=float)
            diff = np.max(arr) - np.min(arr)
            out[dst] = 50.0 if diff == 0 else np.round(((arr - np.min(arr)) / diff) * 100, 1)
        return out

    def evaluate(self, weights: dict, max_budget: float) -> pd.DataFrame:
        if max_budget <= 0 or sum(weights.values()) <= 0:
            raise ValueError("예산과 가중치 합계는 0보다 커야 합니다.")
        w_sum = sum(weights.values())
        w = {k: v / w_sum for k, v in weights.items()}
        df = self.norm_df.copy()

        infra = (
            df["쇼핑점수"].to_numpy() * w["쇼핑"]
            + df["교육점수"].to_numpy() * w["교육"]
            + df["여가점수"].to_numpy() * w["여가"]
            + df["복지점수"].to_numpy() * w["복지"]
        )
        df["인프라종합점수"] = np.round(infra, 1)

        rent = df["기준월주거비(만원)"].to_numpy(dtype=float)
        df["예산충족"] = np.where(rent <= max_budget, "예산 내", "예산 초과")
        penalty = np.where(rent <= max_budget, 1.0, 0.75)
        df["가성비지수"] = np.round((df["인프라종합점수"] / rent) * 100 * penalty, 1)

        df = df.sort_values(by=["가성비지수", "인프라종합점수"], ascending=False).reset_index(drop=True)
        df.insert(0, "순위", np.arange(1, len(df) + 1))
        return df
