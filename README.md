# 我的钱 Money List

A small offline desktop program to plan where each month's money goes. Written in Python with Tkinter, with Chinese and English labels.

## Features

- A list for each month: item, type, amount, and a tick when it is paid or saved
- New months copy the previous month's plan automatically
- Copy one month's plan to all later months
- Summary of planned, unplanned, done and to-do amounts, with a warning when you go over your income
- Pie chart showing each type's share of your income

## Run

You need Windows and Python 3 (Tkinter is included). There is nothing else to install.

Double-click `Money List.bat`, or run:

```
python money_list.py
```

## Your data

Everything is saved in `data.json` next to the program, only on your PC. The file is in `.gitignore`, so it is not uploaded to GitHub.

The first month starts with sample numbers. Change them in the app.
