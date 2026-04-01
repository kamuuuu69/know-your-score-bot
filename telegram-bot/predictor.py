import joblib
import pandas as pd
import numpy as np

def engineer_features(df, base_cols):
    out = df.copy()
    eps = 1e-5
    
    study = out['study_hours'].clip(lower=0)
    attend = out['class_attendance'].clip(lower=0)
    sleep = out['sleep_hours'].clip(lower=0)
    
    out['study_hours_squared'] = out['study_hours'] ** 2
    out['class_attendance_squared'] = out['class_attendance'] ** 2
    out['sleep_hours_squared'] = out['sleep_hours'] ** 2
    out['age_squared'] = out['age'] ** 2
    
    out['log_study_hours'] = np.log1p(study)
    out['log_class_attendance'] = np.log1p(attend)
    out['log_sleep_hours'] = np.log1p(sleep)
    
    out['sqrt_study_hours'] = np.sqrt(study)
    out['sqrt_class_attendance'] = np.sqrt(attend)
    
    out['study_hours_times_attendance'] = out['study_hours'] * out['class_attendance']
    out['study_hours_times_sleep'] = out['study_hours'] * out['sleep_hours']
    out['attendance_times_sleep'] = out['class_attendance'] * out['sleep_hours']
    out['age_times_study_hours'] = out['age'] * out['study_hours']
    
    out['study_hours_over_sleep'] = out['study_hours'] / (out['sleep_hours'] + eps)
    out['attendance_over_sleep'] = out['class_attendance'] / (out['sleep_hours'] + eps)
    out['attendance_over_study'] = out['class_attendance'] / (out['study_hours'] + eps)
    
    ordinal_maps = {
        'sleep_quality': {'poor': 0, 'average': 1, 'good': 2},
        'facility_rating': {'low': 0, 'medium': 1, 'high': 2},
        'exam_difficulty': {'easy': 0, 'moderate': 1, 'hard': 2}
    }
    for col, mapping in ordinal_maps.items():
        out[f'{col}_numeric'] = out[col].map(mapping).fillna(1).astype(int)
    
    out['study_hours_times_sleep_quality'] = out['study_hours'] * out['sleep_quality_numeric']
    out['attendance_times_facility'] = out['class_attendance'] * out['facility_rating_numeric']
    out['sleep_hours_times_difficulty'] = out['sleep_hours'] * out['exam_difficulty_numeric']
    out['facility_x_sleepq'] = out['facility_rating_numeric'] * out['sleep_quality_numeric']
    out['difficulty_x_facility'] = out['exam_difficulty_numeric'] * out['facility_rating_numeric']
    
    out['high_att_high_study'] = ((out['class_attendance'] >= 90) & (out['study_hours'] >= 6)).astype(int)
    out['ideal_sleep_flag'] = ((out['sleep_hours'] >= 7) & (out['sleep_hours'] <= 9)).astype(int)
    out['high_study_flag'] = (out['study_hours'] >= 7).astype(int)
    
    out['efficiency'] = (out['study_hours'] * out['class_attendance']) / (out['sleep_hours'] + 1)
    
    out['sleep_gap_8'] = (out['sleep_hours'] - 8.0).abs()
    out['attendance_gap_100'] = (out['class_attendance'] - 100.0).abs()

    out['study_bin_num'] = pd.cut(out['study_hours'], bins=5, labels=False).astype(int)
    out['attendance_bin_num'] = pd.cut(out['class_attendance'], bins=5, labels=False).astype(int)
    out['sleep_bin_num'] = pd.cut(out['sleep_hours'], bins=5, labels=False).astype(int)
    out['age_bin_num'] = pd.cut(out['age'], bins=5, labels=False).astype(int)
    
    engineered_cols = [
        'study_hours_squared', 'class_attendance_squared', 'sleep_hours_squared', 'age_squared',
        'log_study_hours', 'log_class_attendance', 'log_sleep_hours',
        'sqrt_study_hours', 'sqrt_class_attendance',
        'study_hours_times_attendance', 'study_hours_times_sleep', 'attendance_times_sleep',
        'age_times_study_hours',
        'study_hours_over_sleep', 'attendance_over_sleep', 'attendance_over_study',
        'sleep_quality_numeric', 'facility_rating_numeric', 'exam_difficulty_numeric',
        'study_hours_times_sleep_quality', 'attendance_times_facility', 'sleep_hours_times_difficulty',
        'facility_x_sleepq', 'difficulty_x_facility',
        'high_att_high_study', 'ideal_sleep_flag', 'high_study_flag',
        'efficiency',
        'sleep_gap_8', 'attendance_gap_100',
        'study_bin_num', 'attendance_bin_num', 'sleep_bin_num', 'age_bin_num'
    ]
    
    return out[base_cols + engineered_cols], engineered_cols

class ScorePredictor:
    def __init__(self, model_path='test_score_predictor.pkl'):
        data = joblib.load(model_path)
        self.model = data['model']
        self.selected_features = data['features']
        self.cat_features = data['cat_features']

    def predict(self, user_data: dict):
        df = pd.DataFrame([user_data])
        
        X_engineered, _ = engineer_features(df, base_cols=list(user_data.keys()))
        
        X_final = X_engineered[self.selected_features]
        
        prediction = self.model.predict(X_final)[0]
        return np.clip(prediction, 0, 100)
    
    def convert_score(score, system):
        score = max(0, min(100, score))
        if system == "5":
            if score >= 85: return "5"
            if score >= 65: return "4"
            if score >= 40: return "3"
            return "2 (Неуд.)"
        elif system == "12":
            return str(round(score / 100 * 11) + 1)
        elif system == "ABC":
            if score >= 90: return "A"
            if score >= 80: return "B"
            if score >= 70: return "C"
            if score >= 60: return "D"
            return "F"
        return f"{score:.1f}"
    
    def predict_with_interval(self, user_data: dict, rmse=9.8):
        df = pd.DataFrame([user_data])
        X_engineered, _ = engineer_features(df, base_cols=list(user_data.keys()))
        X_final = X_engineered[self.selected_features]
        
        base_pred = self.model.predict(X_final)[0]
        
        lower = np.clip(base_pred - rmse, 0, 100)
        upper = np.clip(base_pred + rmse, 0, 100)
        
        return lower, base_pred, upper