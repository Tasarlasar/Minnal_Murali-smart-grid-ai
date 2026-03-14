# Tableau Quick Reference - AGSE Data

## 🎯 Field Type Cheat Sheet

### At a Glance

```
📅 = Date/Time field
Abc = Text/String field  
# = Number field
🔵 = Blue pill (Discrete/Dimension)
🟢 = Green pill (Continuous/Measure)
```

---

## 📊 All Fields Quick Reference

| Field | Icon | Pill | Agg | Where to Use |
|-------|------|------|-----|--------------|
| timestamp | 📅 | 🔵 | - | X-axis (time) |
| year | # | 🔵 | - | Filter |
| month | # | 🔵 | - | Filter/Group |
| month_name | Abc | 🔵 | - | Labels |
| day | # | 🔵 | - | Calendar |
| hour | # | 🔵 | - | X-axis (patterns) |
| day_of_week | # | 🔵 | - | Filter |
| day_name | Abc | 🔵 | - | Labels |
| risk_level | Abc | 🔵 | - | Color/Filter |
| grid_demand | # | 🟢 | AVG | Y-axis (main metric) |
| solar | # | 🟢 | AVG | Y-axis (generation) |
| wind | # | 🟢 | AVG | Y-axis (generation) |
| EV_load | # | 🟢 | AVG | Y-axis (load) |
| grid_stress | # | 🟢 | AVG | Y-axis (target) |
| predicted_grid_stress | # | 🟢 | AVG | Y-axis (prediction) |
| risk_score | # | 🟢 | AVG | Color/Size |
| renewable_share | # | 🟢 | AVG | Gauge/KPI |

---

## 🎨 Color Codes (Copy These!)

### Risk Levels
```
LOW:      #2ECC71  (Green)
MODERATE: #F39C12  (Yellow)
HIGH:     #E67E22  (Orange)
CRITICAL: #E74C3C  (Red)
```

### Energy Sources
```
Grid Demand: #3498DB  (Blue)
Solar:       #F1C40F  (Yellow)
Wind:        #1ABC9C  (Teal)
EV Load:     #9B59B6  (Purple)
```

---

## 📈 Top 5 Visualizations (Copy-Paste Steps)

### 1. Grid Stress Timeline
```
Columns: timestamp (🔵 continuous)
Rows:    AVG(grid_stress) (🟢)
         AVG(predicted_grid_stress) (🟢)
Marks:   Line
Colors:  Blue (#3498DB), Orange (#E67E22)
```

### 2. Risk Pie Chart
```
View:    risk_level (🔵)
Auto:    CNT(risk_level) (🟢)
Marks:   Pie
Color:   risk_level → Use colors above
Label:   Add Table Calc → Percent of Total
```

### 3. Hourly Patterns
```
Columns: hour (🔵 discrete)
Rows:    AVG(grid_demand_mean) (🟢)
Marks:   Bar
Color:   AVG(grid_demand_mean) → Gradient
```

### 4. Renewable vs Demand
```
Columns: timestamp (🔵 continuous)
Rows:    AVG(grid_demand) (🟢) → Line
         AVG(solar) (🟢) → Area
         AVG(wind) (🟢) → Area
Stack:   Analysis → Stack Marks → On
```

### 5. Risk Heatmap
```
Columns: day (🔵 discrete)
Rows:    month_name (🔵 discrete)
Marks:   Square
Color:   AVG(risk_score) → Red-Yellow-Green
Filter:  year
```

---

## ⚡ Common Actions

### Change Aggregation
```
Right-click pill → Measure → [SUM/AVG/COUNT/etc.]
```

### Convert Discrete ↔ Continuous
```
Right-click pill → Discrete or Continuous
```

### Change Date Level
```
Right-click timestamp → [Year/Quarter/Month/Day/Hour]
```

### Add Filter
```
Drag field to Filters shelf → Select values
```

### Create Calculated Field
```
Right-click Data pane → Create Calculated Field
Name: [Your Name]
Formula: [Your Formula]
```

### Dual Axis
```
Drag 2nd measure to Rows
Right-click 2nd axis → Dual Axis
Right-click axis → Synchronize Axis
```

### Change Mark Type
```
Click Marks card dropdown → [Automatic/Bar/Line/Area/Pie/etc.]
```

---

## 🔧 Troubleshooting Quick Fixes

| Problem | Quick Fix |
|---------|-----------|
| Can't find "Number of Records" | Create calc field: `1`, use SUM |
| Date showing as text | Data Source → Click field → Date & Time |
| Wrong aggregation | Right-click pill → Measure → Change |
| Blue when should be green | Right-click → Continuous |
| Green when should be blue | Right-click → Discrete |
| Slow performance | Data → Extract Data |
| Missing data | Check Filters shelf |
| Can't synchronize axis | Both must be same measure type |

---

## 📐 Calculated Field Formulas

### Copy-Paste These

**Renewable Percentage**
```
[renewable_share] * 100
```

**Prediction Error**
```
ABS([grid_stress] - [predicted_grid_stress])
```

**Prediction Accuracy**
```
(1 - (ABS([grid_stress] - [predicted_grid_stress]) / [grid_stress])) * 100
```

**Peak Hour Flag**
```
IF [hour] >= 17 AND [hour] <= 21 THEN "Peak" ELSE "Off-Peak" END
```

**Season**
```
IF [month] IN (12, 1, 2) THEN "Winter"
ELSEIF [month] IN (3, 4, 5) THEN "Spring"
ELSEIF [month] IN (6, 7, 8) THEN "Summer"
ELSE "Fall"
END
```

**Supply-Demand Gap**
```
[grid_demand] - ([solar] + [wind])
```

**Record Count (if needed)**
```
1
```
(Use as SUM)

---

## 🎯 Dashboard Layout Template

### Executive Dashboard (3x2 Grid)

```
┌─────────────────┬─────────────────┐
│  Risk Gauge     │  Current KPIs   │
│  (Large)        │  (Large)        │
├─────────────────┴─────────────────┤
│  Grid Stress Timeline             │
│  (Full Width)                     │
├─────────────────┬─────────────────┤
│  Hourly Pattern │  Risk Events    │
│  (Medium)       │  (Medium)       │
└─────────────────┴─────────────────┘
```

### Filters to Add
- Date Range (top right)
- Risk Level (top right)
- Hour (if needed)

### Actions to Set
- Click to filter (Dashboard → Actions → Filter)
- Hover to highlight

---

## ✅ Pre-Flight Checklist

Before starting:
- [ ] Data imported
- [ ] timestamp = Date & Time (📅)
- [ ] risk_level = String (Abc)
- [ ] Numbers = Number (decimal) (#)
- [ ] Extract created (for speed)
- [ ] Colors defined
- [ ] This guide open!

---

## 🆘 Emergency Help

**Can't figure it out?**
1. Press F1 in Tableau
2. Check TABLEAU_VISUALIZATION_GUIDE.md (detailed)
3. Check data_dictionary.csv (field meanings)
4. Tableau Community: community.tableau.com

**Most Common Mistake:**
Using SUM when you should use AVG (or vice versa)
- SUM = Add all values (use for totals)
- AVG = Average of values (use for rates/means)

---

**Print this page and keep it next to your computer!** 🖨️
