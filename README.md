# Project overview

This telegram bot is used to predict user's test score based on:

    * Age
    * Course
    * Sleeping hours
    * Sleep quality
    * Class attendency
    * Study method
    * Study hours
    * Exam difficulty

Result can be shown in four diffirent score systems:

    * 2 - 5
    * 1 - 12
    * F - A
    * 0 - 100

Interval, in which user score is most likely to be determined by confidence interval, which is centered around prediction and it's size is based on RMSE of original model (9.85 in this case)

Bot can be used in two languages - English and Russian, having all text and buttons translated.

# Tech stack

    * Framework: aiogram 3.x (Asyncio) - bot logic and states.

    * Machine Learning: CatBoostRegressor - main model used for predictions.

    * Data Analysis: pandas, scikit-learn - data preprocessing and feature engineering.

    * Deployment: Joblib - serialization of trained model.