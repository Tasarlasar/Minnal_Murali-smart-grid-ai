# AGSE Tableau Visualization Guide

## 📊 Overview

This guide explains how to create powerful visualizations of the AGSE (Autonomous Grid Stability Engine) data using Tableau.

---

## 📁 Exported Data Files

All files are located in `data/tableau/`:

| File | Rows | Description | Use Case |
|------|------|-------------|----------|
| `agse_main_dataset.csv` | 50,401 | Complete hourly data with predictions | Detailed time-series analysis |
| `agse_hourly_patterns.csv` | 24 | Hourly aggregates (0-23h) | Daily pattern analysis |
| `agse_daily_summary.csv` | 2,101 | Daily aggregates | Trend analysis |
| `agse_risk_events.csv` | 4,740 | High-risk periods only (score >75) | Risk event analysis |
| `agse_monthly_summary.csv` | 70 | Monthly aggregates | Long-term trends |
| `data_dictionary.csv` | 23 | Column descriptions | Reference |

---

## 🚀 Quick Start with Tableau

### Step 1: Import Data

1. Open Tableau Desktop
2. Click "Connect" → "Text file"
3. Navigate to `smart-grid-ai/data/tableau/`
4. Select `agse_main_dataset.csv`
5. Click "Open"

### Step 2: Data Preparation & Field Setup

**CRITICAL: Set Correct Data Types**

In the Data Source tab, verify these settings:

| Field | Icon Should Be | Action if Wrong |
|-------|----------------|-----------------|
| timestamp | 📅 Calendar | Click → Change to "Date & Time" |
| risk_level | Abc Text | Click → Change to "String" |
| grid_demand | # Number | Click → Change to "Number (decimal)" |
| solar | # Number | Click → Change to "Number (decimal)" |
| wind | # Number | Click → Change to "Number (decimal)" |
| risk_score | # Number | Click → Change to "Number (decimal)" |
| hour | # Number | Keep as Number |
| is_weekend | # Number | Keep as Number (0/1) |

**Understanding the Data Pane**:
- **Dimensions** (top section, blue background): Categories, dates, text
- **Measures** (bottom section, orange background): Numbers to aggregate
- **Generated Fields** (bottom): Tableau auto-creates "Latitude", "Longitude", "Number of Records"

### Step 3: Understanding Pills

When you drag fields to the view, they become "pills":

**🔵 Blue Pill = Discrete**
- Creates separate headers/categories
- Example: Each hour (0, 1, 2, ..., 23) as separate column
- Use for: Grouping, categories, labels

**🟢 Green Pill = Continuous**
- Creates axis with range
- Example: Hours as continuous timeline (0 → 23)
- Use for: Measurements, trends, calculations

**To Convert**:
- Right-click pill → "Discrete" or "Continuous"
- Or right-click pill → "Dimension" or "Measure"

### Step 4: Common Aggregations

When you drag a Measure to the view, Tableau adds aggregation:

| What You See | Meaning | When to Use |
|--------------|---------|-------------|
| SUM(grid_demand) | Total of all values | Total energy |
| AVG(grid_demand) | Average of values | Typical demand |
| COUNT(risk_level) | Number of records | How many events |
| COUNTD(risk_level) | Unique values | How many categories |
| MIN(grid_stress) | Lowest value | Minimum stress |
| MAX(grid_stress) | Highest value | Peak stress |

**To Change Aggregation**:
- Right-click on the pill → "Measure" → Select aggregation

---

## � Field Reference Guide

### Understanding Tableau Field Types

Before creating visualizations, understand these key concepts:

#### 🔵 **Dimensions** (Blue Pills)
- **What**: Categorical data, labels, dates
- **Examples**: risk_level, timestamp, hour, day_name
- **Use for**: Grouping, filtering, labeling
- **Aggregation**: None (they ARE the groups)

#### 🟢 **Measures** (Green Pills)
- **What**: Numerical data that can be aggregated
- **Examples**: grid_demand, solar, wind, risk_score
- **Use for**: Calculations, values, metrics
- **Aggregation**: SUM, AVG, MIN, MAX, COUNT, etc.

#### Discrete vs Continuous
- **Discrete** (Blue): Individual, separate values (categories)
- **Continuous** (Green): Range of values (numbers, dates)

---

## 📊 Complete Field Specifications

| Field Name | Data Type | Dimension/Measure | Discrete/Continuous | Default Aggregation | Typical Use |
|------------|-----------|-------------------|---------------------|---------------------|-------------|
| **timestamp** | Date & Time | Dimension | Continuous (Blue) | None | X-axis for time series |
| **year** | Integer | Dimension | Discrete (Blue) | None | Filter, grouping |
| **month** | Integer | Dimension | Discrete (Blue) | None | Filter, grouping |
| **month_name** | String | Dimension | Discrete (Blue) | None | Labels, grouping |
| **day** | Integer | Dimension | Discrete (Blue) | None | Calendar view |
| **hour** | Integer | Dimension | Discrete (Blue) | None | Hourly patterns |
| **day_of_week** | Integer | Dimension | Discrete (Blue) | None | Weekly patterns |
| **day_name** | String | Dimension | Discrete (Blue) | None | Labels |
| **quarter** | Integer | Dimension | Discrete (Blue) | None | Quarterly analysis |
| **week_of_year** | Integer | Dimension | Discrete (Blue) | None | Weekly trends |
| **grid_demand** | Number | Measure | Continuous (Green) | AVG or SUM | Primary metric |
| **solar** | Number | Measure | Continuous (Green) | AVG or SUM | Renewable generation |
| **wind** | Number | Measure | Continuous (Green) | AVG or SUM | Renewable generation |
| **price** | Number | Measure | Continuous (Green) | AVG | Market analysis |
| **EV_load** | Number | Measure | Continuous (Green) | AVG or SUM | EV impact |
| **prosumer_solar** | Number | Measure | Continuous (Green) | AVG or SUM | Distributed generation |
| **prosumer_demand** | Number | Measure | Continuous (Green) | AVG or SUM | Prosumer consumption |
| **net_load** | Number | Measure | Continuous (Green) | AVG or SUM | Calculated metric |
| **grid_stress** | Number | Measure | Continuous (Green) | AVG or SUM | Target variable |
| **predicted_grid_stress** | Number | Measure | Continuous (Green) | AVG or SUM | ML prediction |
| **renewable_share** | Number | Measure | Continuous (Green) | AVG | Percentage (0-1) |
| **risk_score** | Number | Measure | Continuous (Green) | AVG | Risk metric (0-100) |
| **risk_level** | String | Dimension | Discrete (Blue) | None | Categories: LOW/MODERATE/HIGH/CRITICAL |
| **demand_lag_1h** | Number | Measure | Continuous (Green) | AVG | Lagged feature |
| **demand_lag_24h** | Number | Measure | Continuous (Green) | AVG | Lagged feature |
| **demand_rolling_mean_24h** | Number | Measure | Continuous (Green) | AVG | Rolling statistic |
| **demand_rolling_std_24h** | Number | Measure | Continuous (Green) | AVG | Volatility measure |
| **is_peak_hour** | Integer | Dimension | Discrete (Blue) | None | Boolean (0/1) |
| **is_weekend** | Integer | Dimension | Discrete (Blue) | None | Boolean (0/1) |

### Quick Reference: When to Use Each Aggregation

| Aggregation | Use When | Example |
|-------------|----------|---------|
| **SUM** | Total amount matters | Total energy consumed |
| **AVG** | Average value matters | Average demand per hour |
| **COUNT** | Number of records matters | Number of high-risk events |
| **COUNTD** | Unique values matter | Distinct days with issues |
| **MIN** | Lowest value matters | Minimum demand |
| **MAX** | Highest value matters | Peak demand |
| **MEDIAN** | Middle value matters | Typical demand (outlier-resistant) |

---

## 📈 Recommended Visualizations

### 1. Grid Stress Over Time (Line Chart)

**Purpose**: Monitor grid stress trends and predictions

**Steps**:
1. Drag `timestamp` to Columns
   - 📅 **Type**: Date & Time (Dimension)
   - 🔵 **Discrete/Continuous**: Continuous (blue pill)
   - **Aggregation**: None (it's a dimension)
   - **Date Level**: Exact Date or Day (right-click to change)

2. Drag `grid_stress` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG or SUM (right-click to change)
   - **Recommended**: AVG(grid_stress)

3. Drag `predicted_grid_stress` to Rows (creates dual axis)
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(predicted_grid_stress)

4. Right-click on second Y-axis → "Synchronize Axis"

5. Click on "All" marks card → Change to "Line"

6. Color coding:
   - Click on `AVG(grid_stress)` marks card → Color → Blue (#3498DB)
   - Click on `AVG(predicted_grid_stress)` marks card → Color → Orange (#E67E22)
   - Change line style to dashed for predicted

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| timestamp | Dimension | Blue | None | Columns |
| grid_stress | Measure | Green | AVG | Rows |
| predicted_grid_stress | Measure | Green | AVG | Rows |

**Insights**: Compare actual vs predicted grid stress

---

### 2. Risk Level Distribution (Pie Chart)

**Purpose**: Understand risk level breakdown

**Steps**:
1. Drag `risk_level` to the view (center area)
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None (it's a dimension)
   - **Values**: LOW, MODERATE, HIGH, CRITICAL

2. Tableau will automatically create a count (CNT(risk_level))
   - 📊 **Type**: Generated Measure
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: COUNT or COUNTD (Count Distinct)

3. Change mark type to "Pie" (from dropdown at top left of Marks card)

4. Drag `risk_level` to Color on the Marks card
   - This colors each slice by risk level

5. Drag `CNT(risk_level)` or the generated count to Label
   - Shows count on each slice

6. Right-click on the color legend → Edit Colors
   - Customize colors:
     - LOW: #2ECC71 (Green)
     - MODERATE: #F39C12 (Yellow)
     - HIGH: #E67E22 (Orange)
     - CRITICAL: #E74C3C (Red)

7. Right-click on the pie → Add Table Calculation → Percent of Total
   - Shows percentages instead of counts

**Alternative Method (Manual Count)**:
1. Right-click in Data pane → Create Calculated Field
2. Name: "Record Count", Formula: `1`
3. Drag `risk_level` to Columns
   - 🔵 Discrete dimension
4. Drag `Record Count` to Rows
   - Change to SUM(Record Count)
   - 🟢 Continuous measure
5. Follow steps 3-7 above

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| risk_level | Dimension | Blue | None | Color, Label |
| CNT(risk_level) | Measure | Green | COUNT | Angle (auto) |

**Insights**: Percentage of time in each risk state

**Note**: Tableau automatically generates "Number of Records" in the Measures section. If you don't see it, use the alternative method.

---

### 3. Hourly Demand Patterns (Bar Chart)

**Purpose**: Identify peak demand hours

**Data Source**: Use `agse_hourly_patterns.csv`

**Steps**:
1. Drag `hour` to Columns
   - 📊 **Type**: Number (can be Dimension or Measure)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill) - convert if needed
   - **Aggregation**: None (use as dimension)
   - **Values**: 0-23 (hours of day)
   - **Right-click** → Convert to Dimension if it's green

2. Drag `grid_demand_mean` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG or SUM
   - **Recommended**: AVG(grid_demand_mean)

3. Add error bars for variability:
   - Click on Marks card → Add `grid_demand_std` to Detail
   - Analytics pane → Drag "Reference Line" to Cell
   - Select "Distribution Band" → Use `grid_demand_std`

4. Color by demand level:
   - Drag `grid_demand_mean` to Color
   - Use gradient: Light Blue → Dark Blue

5. Format X-axis:
   - Right-click X-axis → Edit Axis
   - Set range: 0 to 23
   - Tick marks: Every 1 hour

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| hour | Dimension | Blue | None | Columns |
| grid_demand_mean | Measure | Green | AVG | Rows |
| grid_demand_std | Measure | Green | AVG | Error bars |

**Insights**: Daily demand patterns and variability

---

### 4. Renewable vs Demand (Dual Axis)

**Purpose**: Visualize supply-demand balance

**Steps**:
1. Drag `timestamp` to Columns
   - 📅 **Type**: Date & Time (Dimension)
   - 🔵 **Discrete/Continuous**: Continuous (blue pill)
   - **Date Level**: Day or Week (for better performance)

2. Drag `grid_demand` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(grid_demand)

3. Drag `solar` to Rows (below grid_demand)
   - 📊 **Type**: Number (Measure)
   - 🟢 **Continuous**: Green pill
   - **Aggregation**: AVG(solar)

4. Drag `wind` to Rows (below solar)
   - 📊 **Type**: Number (Measure)
   - 🟢 **Continuous**: Green pill
   - **Aggregation**: AVG(wind)

5. Create dual axis:
   - Right-click on `AVG(solar)` axis → Dual Axis
   - Right-click on `AVG(wind)` axis → Dual Axis
   - Right-click on right Y-axis → Synchronize Axis

6. Stack solar and wind:
   - Click on `AVG(solar)` marks card → Change to Area
   - Click on `AVG(wind)` marks card → Change to Area
   - Analysis → Stack Marks → On

7. Keep demand as line:
   - Click on `AVG(grid_demand)` marks card → Change to Line
   - Color: Blue (#3498DB)
   - Make line thicker (Size)

8. Color the areas:
   - Solar: Yellow (#F1C40F)
   - Wind: Teal (#1ABC9C)

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location | Mark Type |
|-------|------|------------|-------------|----------|-----------|
| timestamp | Dimension | Blue | None | Columns | - |
| grid_demand | Measure | Green | AVG | Rows | Line |
| solar | Measure | Green | AVG | Rows | Area |
| wind | Measure | Green | AVG | Rows | Area |

**Insights**: Renewable contribution to demand

---

### 5. Risk Score Heatmap (Calendar View)

**Purpose**: Identify high-risk periods

**Steps**:
1. Drag `day` to Columns
   - 📊 **Type**: Number (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Values**: 1-31 (days of month)

2. Drag `month_name` to Rows
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Sort**: January → December

3. Drag `risk_score` to Color
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(risk_score)

4. Change mark type to "Square"

5. Configure color scheme:
   - Click Color → Edit Colors
   - Palette: Red-Yellow-Green (Diverging)
   - Center: 50 (medium risk)
   - Reversed: Yes (Red = high, Green = low)

6. Add `year` to Filters
   - 🔵 Discrete dimension
   - Show filter control on dashboard

7. Add labels (optional):
   - Drag `AVG(risk_score)` to Label
   - Format: Show only if > 75

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| day | Dimension | Blue | None | Columns |
| month_name | Dimension | Blue | None | Rows |
| risk_score | Measure | Green | AVG | Color |
| year | Dimension | Blue | None | Filters |

**Insights**: Seasonal risk patterns

---

### 6. EV Load Impact (Scatter Plot)

**Purpose**: Analyze EV charging impact on grid stress

**Steps**:
1. Drag `EV_load` to Columns
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(EV_load)

2. Drag `grid_stress` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(grid_stress)

3. Drag `risk_level` to Color
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Colors**: Use risk color scheme

4. Change mark type to "Circle"

5. Adjust circle size:
   - Drag `risk_score` to Size
   - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Larger circles = higher risk

6. Add trend line:
   - Analytics pane → Drag "Trend Line" to view
   - Model: Linear
   - Show R² value and equation

7. Add tooltips:
   - Drag `timestamp`, `grid_demand`, `renewable_share` to Tooltip
   - Format for readability

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| EV_load | Measure | Green | AVG | Columns (X-axis) |
| grid_stress | Measure | Green | AVG | Rows (Y-axis) |
| risk_level | Dimension | Blue | None | Color |
| risk_score | Measure | Green | AVG | Size |

**Insights**: Correlation between EV load and grid stress

---

### 7. Renewable Penetration Gauge

**Purpose**: Show current renewable share

**Steps**:
1. Create calculated field "Renewable Percentage":
   - Right-click Data pane → Create Calculated Field
   - Name: `Renewable Percentage`
   - Formula: `[renewable_share] * 100`
   - 📊 **Type**: Number (Measure)
   - 🟢 **Continuous**: Green pill

2. Drag `Renewable Percentage` to Columns
   - **Aggregation**: AVG(Renewable Percentage)

3. Change mark type to "Gantt Bar"

4. Create reference lines for targets:
   - Analytics pane → Reference Line → Cell
   - Add lines at: 20%, 30%, 40%
   - Label: "Target"
   - Color: Gray dashed lines

5. Format as gauge:
   - Right-click axis → Edit Axis
   - Range: Fixed 0 to 100
   - Title: "Renewable Penetration %"

6. Color by value:
   - Drag `AVG(Renewable Percentage)` to Color
   - Edit Colors: Red (0%) → Yellow (30%) → Green (50%+)

7. Add current value label:
   - Drag `AVG(Renewable Percentage)` to Label
   - Format: Show as percentage with 1 decimal

**Alternative: Bullet Graph**
1. Drag `Renewable Percentage` to Columns (AVG)
2. Change mark type to "Gantt Bar"
3. Drag `Renewable Percentage` to Size
4. Analytics → Reference Distribution → Percentiles
5. Set targets at 25%, 50%, 75%

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| Renewable Percentage (calc) | Measure | Green | AVG | Columns, Color, Label |

**Insights**: Progress toward renewable targets

---

### 8. Monthly Trend Dashboard

**Purpose**: Long-term trend analysis and seasonality detection

**Data Source**: Use `agse_monthly_summary.csv`

**Steps**:

**Chart 1: Grid Demand Trends**
1. Drag `year_month` to Columns
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Format**: YYYY-MM (e.g., "2015-01")

2. Drag `grid_demand_mean` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(grid_demand_mean)

3. Drag `grid_demand_max` to Rows (same axis)
   - 📊 **Type**: Number (Measure)
   - 🟢 **Continuous**: Green pill
   - **Aggregation**: AVG(grid_demand_max)

4. Change mark type to "Line"

5. Color coding:
   - Mean: Blue (#3498DB) - solid line
   - Max: Red (#E74C3C) - dashed line

6. Add reference band for typical range:
   - Analytics → Reference Band
   - Between mean ± 1 standard deviation

**Chart 2: Renewable Generation Trends**
1. Drag `year_month` to Columns
   - 🔵 Discrete dimension

2. Drag `solar_mean` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(solar_mean)

3. Drag `wind_mean` to Rows (same axis)
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(wind_mean)

4. Mark type: Line

5. Colors:
   - Solar: Yellow (#F1C40F)
   - Wind: Teal (#1ABC9C)

**Chart 3: Grid Stress Evolution**
1. Drag `year_month` to Columns
   - 🔵 Discrete dimension

2. Drag `grid_stress_mean` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(grid_stress_mean)

3. Drag `grid_stress_max` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(grid_stress_max)

4. Add `grid_stress_std` as error bars:
   - Drag to Detail
   - Analytics → Distribution Band

5. Colors:
   - Mean: Dark Blue (#2C3E50)
   - Max: Orange (#E67E22)

**Chart 4: Risk Score Trends**
1. Drag `year_month` to Columns
   - 🔵 Discrete dimension

2. Drag `risk_score_mean` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(risk_score_mean)

3. Add reference lines:
   - 25: LOW threshold (Green)
   - 50: MODERATE threshold (Yellow)
   - 75: HIGH threshold (Orange)

4. Color by value:
   - Drag `AVG(risk_score_mean)` to Color
   - Gradient: Green → Yellow → Red

5. Add trend line:
   - Analytics → Trend Line
   - Show equation and R²

**Dashboard Assembly**:
1. Create new dashboard
2. Arrange in 2x2 grid:
   - Top Left: Grid Demand
   - Top Right: Renewable Generation
   - Bottom Left: Grid Stress
   - Bottom Right: Risk Score
3. Add title: "Monthly Trends - Long-term Analysis"
4. Add filter for year range (applies to all)
5. Synchronize X-axes for easy comparison

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location | Chart |
|-------|------|------------|-------------|----------|-------|
| year_month | Dimension | Blue | None | Columns | All |
| grid_demand_mean | Measure | Green | AVG | Rows | Chart 1 |
| grid_demand_max | Measure | Green | AVG | Rows | Chart 1 |
| solar_mean | Measure | Green | AVG | Rows | Chart 2 |
| wind_mean | Measure | Green | AVG | Rows | Chart 2 |
| grid_stress_mean | Measure | Green | AVG | Rows | Chart 3 |
| grid_stress_max | Measure | Green | AVG | Rows | Chart 3 |
| grid_stress_std | Measure | Green | AVG | Detail | Chart 3 |
| risk_score_mean | Measure | Green | AVG | Rows, Color | Chart 4 |

**Insights**: 
- Seasonal patterns in demand and generation
- Long-term growth trends
- Increasing/decreasing grid stress over time
- Correlation between renewable penetration and risk

---

### 9. Risk Event Timeline

**Purpose**: Highlight critical events and analyze root causes

**Data Source**: Use `agse_risk_events.csv` (pre-filtered to risk_score > 75)

**Steps**:

1. Drag `timestamp` to Columns
   - 📅 **Type**: Date & Time (Dimension)
   - 🔵 **Discrete/Continuous**: Continuous (blue pill)
   - **Aggregation**: None
   - **Date Level**: Exact Date or Hour (for detailed view)

2. Drag `risk_score` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(risk_score) or no aggregation
   - **Range**: 75-100 (since data is pre-filtered)

3. Drag `risk_level` to Color
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Values**: HIGH, CRITICAL only

4. Change mark type to "Circle" or "Shape"

5. Configure colors:
   - HIGH: #E67E22 (Orange)
   - CRITICAL: #E74C3C (Red)
   - Make circles larger for visibility

6. Add size encoding:
   - Drag `grid_stress` to Size
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(grid_stress)
   - Larger circles = higher stress

7. Create rich tooltips:
   - Drag `grid_demand` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `solar` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `wind` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `EV_load` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `renewable_share` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Format tooltip to show:
     ```
     Time: <timestamp>
     Risk Level: <risk_level>
     Risk Score: <risk_score>
     
     Grid Stress: <grid_stress>
     Grid Demand: <grid_demand>
     
     Renewables:
     - Solar: <solar>
     - Wind: <wind>
     - Share: <renewable_share>%
     
     EV Load: <EV_load>
     ```

8. Add reference lines for severity:
   - 75: HIGH threshold (Orange dashed)
   - 90: CRITICAL threshold (Red dashed)

9. Add filters (show on dashboard):
   - `risk_level`: Allow selection of HIGH/CRITICAL
   - `hour`: Filter by time of day
   - `day_of_week`: Filter by weekday/weekend
   - Date range: Focus on specific periods

10. Add annotations for major events:
    - Right-click on specific points
    - Annotate → Mark
    - Add description of event

**Alternative View: Gantt Chart**
1. Change mark type to "Gantt Bar"
2. Drag `timestamp` to Columns (Continuous)
3. Drag `risk_level` to Rows (Discrete)
4. Drag calculated field "Duration" to Size:
   - Formula: `1` (represents 1 hour)
5. Color by `risk_score`
6. Shows events as horizontal bars by risk level

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| timestamp | Dimension | Blue | None | Columns (X-axis) |
| risk_score | Measure | Green | AVG | Rows (Y-axis) |
| risk_level | Dimension | Blue | None | Color |
| grid_stress | Measure | Green | AVG | Size |
| grid_demand | Measure | Green | AVG | Tooltip |
| solar | Measure | Green | AVG | Tooltip |
| wind | Measure | Green | AVG | Tooltip |
| EV_load | Measure | Green | AVG | Tooltip |
| renewable_share | Measure | Green | AVG | Tooltip |
| hour | Dimension | Blue | None | Filter |
| day_of_week | Dimension | Blue | None | Filter |

**Insights**: 
- When critical events occur (time patterns)
- What causes high-risk events (demand spikes, renewable drops, EV load)
- Duration and frequency of critical periods
- Correlation between risk factors

---

### 10. Prediction Accuracy (Scatter Plot)

**Purpose**: Validate ML model performance and identify prediction errors

**Data Source**: Use `agse_main_dataset.csv`

**Steps**:

1. Drag `grid_stress` to Columns
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(grid_stress) or no aggregation
   - **Label**: "Actual Grid Stress"

2. Drag `predicted_grid_stress` to Rows
   - 📊 **Type**: Number (Measure)
   - 🟢 **Discrete/Continuous**: Continuous (green pill)
   - **Aggregation**: AVG(predicted_grid_stress) or no aggregation
   - **Label**: "Predicted Grid Stress"

3. Change mark type to "Circle"

4. Drag `risk_level` to Color
   - 🏷️ **Type**: String (Dimension)
   - 🔵 **Discrete/Continuous**: Discrete (blue pill)
   - **Aggregation**: None
   - **Colors**: Use standard risk color scheme
     - LOW: #2ECC71 (Green)
     - MODERATE: #F39C12 (Yellow)
     - HIGH: #E67E22 (Orange)
     - CRITICAL: #E74C3C (Red)

5. Add perfect prediction reference line:
   - Analytics pane → Reference Line → Cell
   - Line: Custom
   - Value: Create calculated field "Perfect Prediction"
     - Formula: `AVG([grid_stress])`
   - Or manually: Slope = 1, Intercept = 0
   - Label: "Perfect Prediction (y=x)"
   - Line style: Dashed, Gray
   - This shows where points should fall if predictions were perfect

6. Add trend line to show actual fit:
   - Analytics pane → Trend Line → Linear
   - Show equation: y = mx + b
   - Show R² value
   - Show confidence bands (95%)
   - Line color: Blue (#3498DB)

7. Create calculated field for prediction error:
   - Right-click Data pane → Create Calculated Field
   - Name: "Prediction Error"
   - Formula: `ABS([grid_stress] - [predicted_grid_stress])`
   - 📊 **Type**: Number (Measure)
   - 🟢 **Continuous**: Green pill

8. Drag `Prediction Error` to Size
   - **Aggregation**: AVG(Prediction Error)
   - Larger circles = larger errors
   - Helps identify problematic predictions

9. Add detailed tooltip:
   - Drag `timestamp` to Tooltip
     - 📅 Dimension, 🔵 Discrete
   - Drag `grid_demand` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `solar` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `wind` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `EV_load` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Drag `Prediction Error` to Tooltip
     - 📊 Measure, 🟢 Continuous, AVG aggregation
   - Format tooltip:
     ```
     Time: <timestamp>
     Risk Level: <risk_level>
     
     Actual: <grid_stress>
     Predicted: <predicted_grid_stress>
     Error: <Prediction Error>
     
     Inputs:
     - Demand: <grid_demand>
     - Solar: <solar>
     - Wind: <wind>
     - EV Load: <EV_load>
     ```

10. Add filters for analysis:
    - `risk_level`: Focus on specific risk categories
    - `Prediction Error`: Show only large errors (e.g., > 100)
    - Date range: Analyze specific time periods

11. Format axes:
    - Right-click both axes → Edit Axis
    - Set same range for both (e.g., 0 to max value)
    - Add grid lines for easier reading
    - Title X-axis: "Actual Grid Stress"
    - Title Y-axis: "Predicted Grid Stress"

**Additional Analysis: Error Distribution**

Create a companion histogram:
1. New sheet: Drag `Prediction Error` to Columns
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: No aggregation (or use bins)
2. Drag `Number of Records` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: COUNT
3. Change mark type to "Bar"
4. Right-click `Prediction Error` → Create Bins
   - Bin size: 10 or 20
5. Shows distribution of errors (should be centered near 0)

**Additional Analysis: Error Over Time**

Create a time-series of errors:
1. New sheet: Drag `timestamp` to Columns
   - 📅 Dimension, 🔵 Continuous
   - Date level: Day or Week
2. Drag `Prediction Error` to Rows
   - 📊 Measure, 🟢 Continuous
   - **Aggregation**: AVG(Prediction Error)
3. Add reference line at 0 (perfect prediction)
4. Color by `risk_level`
5. Identifies if model degrades over time

**Field Summary**:
| Field | Type | Pill Color | Aggregation | Location |
|-------|------|------------|-------------|----------|
| grid_stress | Measure | Green | AVG | Columns (X-axis) |
| predicted_grid_stress | Measure | Green | AVG | Rows (Y-axis) |
| risk_level | Dimension | Blue | None | Color |
| Prediction Error (calc) | Measure | Green | AVG | Size, Tooltip |
| timestamp | Dimension | Blue | None | Tooltip |
| grid_demand | Measure | Green | AVG | Tooltip |
| solar | Measure | Green | AVG | Tooltip |
| wind | Measure | Green | AVG | Tooltip |
| EV_load | Measure | Green | AVG | Tooltip |

**Interpreting the Results**:

- **Points on diagonal line**: Perfect predictions
- **Points above line**: Model over-predicts (predicts higher than actual)
- **Points below line**: Model under-predicts (predicts lower than actual)
- **R² close to 1.0**: Excellent model performance
- **R² = 0.9978**: Model explains 99.78% of variance (excellent!)
- **Tight clustering**: Consistent predictions
- **Outliers**: Cases where model struggles (investigate these)

**What to Look For**:

1. **Systematic bias**: All points consistently above/below line
2. **Heteroscedasticity**: Error increases at high/low values
3. **Risk level patterns**: Does model perform worse for certain risk levels?
4. **Time patterns**: Does accuracy degrade over time?

**Insights**: 
- Overall model accuracy (R² value)
- Where model performs well vs poorly
- Systematic prediction biases
- Relationship between prediction error and risk level
- Model reliability for decision-making

---

## 🎨 Dashboard Layout Recommendations

### Executive Dashboard

**Layout**: 3 rows x 2 columns

| Position | Visualization | Size |
|----------|---------------|------|
| Top Left | Risk Level Gauge | Large |
| Top Right | Current Grid Status (KPIs) | Large |
| Middle Left | Grid Stress Timeline | Wide |
| Middle Right | Renewable vs Demand | Wide |
| Bottom Left | Hourly Patterns | Medium |
| Bottom Right | Risk Events Table | Medium |

### Operational Dashboard

**Layout**: 2 rows x 3 columns

| Position | Visualization |
|----------|---------------|
| Row 1, Col 1-3 | Real-time Grid Stress (full width) |
| Row 2, Col 1 | Risk Distribution |
| Row 2, Col 2 | EV Load Impact |
| Row 2, Col 3 | Renewable Penetration |

### Analytical Dashboard

**Layout**: 3 rows x 2 columns

| Position | Visualization |
|----------|---------------|
| Top | Monthly Trends (full width) |
| Middle Left | Prediction Accuracy |
| Middle Right | Feature Importance |
| Bottom Left | Risk Heatmap |
| Bottom Right | Correlation Matrix |

---

## 🎯 Key Calculated Fields

### 1. Renewable Percentage
```
[renewable_share] * 100
```

### 2. Prediction Error
```
ABS([grid_stress] - [predicted_grid_stress])
```

### 3. Prediction Accuracy %
```
(1 - ([Prediction Error] / [grid_stress])) * 100
```

### 4. Peak Hour Indicator
```
IF [hour] >= 17 AND [hour] <= 21 THEN "Peak" ELSE "Off-Peak" END
```

### 5. Season
```
IF [month] IN (12, 1, 2) THEN "Winter"
ELSEIF [month] IN (3, 4, 5) THEN "Spring"
ELSEIF [month] IN (6, 7, 8) THEN "Summer"
ELSE "Fall"
END
```

### 6. Risk Color
```
IF [risk_level] = "LOW" THEN "#00FF00"
ELSEIF [risk_level] = "MODERATE" THEN "#FFFF00"
ELSEIF [risk_level] = "HIGH" THEN "#FFA500"
ELSE "#FF0000"
END
```

### 7. Supply-Demand Gap
```
[grid_demand] - ([solar] + [wind])
```

### 8. EV Impact %
```
([EV_load] / [grid_demand]) * 100
```

---

## 🎨 Color Schemes

### Risk Levels
- **LOW**: #2ECC71 (Green)
- **MODERATE**: #F39C12 (Yellow)
- **HIGH**: #E67E22 (Orange)
- **CRITICAL**: #E74C3C (Red)

### Energy Sources
- **Grid Demand**: #3498DB (Blue)
- **Solar**: #F1C40F (Yellow)
- **Wind**: #1ABC9C (Teal)
- **EV Load**: #9B59B6 (Purple)

### Predictions
- **Actual**: #2C3E50 (Dark Gray)
- **Predicted**: #E67E22 (Orange)

---

## 📊 Interactive Features

### 1. Filters
Add these filters to your dashboard:
- **Date Range**: Allow users to select time period
- **Risk Level**: Filter by risk category
- **Hour**: Focus on specific hours
- **Day of Week**: Compare weekdays vs weekends

### 2. Parameters
Create parameters for:
- **Risk Threshold**: Adjustable risk score cutoff
- **Forecast Horizon**: Select prediction window
- **Aggregation Level**: Hour/Day/Week/Month

### 3. Actions
Set up dashboard actions:
- **Highlight**: Hover to highlight related data
- **Filter**: Click to filter other visualizations
- **URL**: Link to detailed reports

---

## 📈 Advanced Analytics

### 1. Forecasting
Use Tableau's built-in forecasting:
1. Right-click on `timestamp` axis
2. Select "Show Forecast"
3. Configure forecast length (e.g., 7 days)
4. Adjust confidence interval

### 2. Clustering
Identify patterns in grid behavior:
1. Analytics pane → Drag "Cluster" to view
2. Select variables: `grid_demand`, `solar`, `wind`, `EV_load`
3. Adjust number of clusters (3-5 recommended)

### 3. Trend Lines
Add trend lines to identify patterns:
1. Right-click on visualization
2. Select "Trend Lines" → "Show Trend Lines"
3. Choose model: Linear, Logarithmic, Exponential

---

## 🔍 Analysis Tips

### Finding Peak Stress Events
1. Filter `risk_score` > 90
2. Sort by `grid_stress` descending
3. Analyze common characteristics:
   - Time of day
   - Day of week
   - Renewable share
   - EV load

### Identifying Patterns
1. Use `agse_hourly_patterns.csv`
2. Create bar chart of average demand by hour
3. Add error bars for variability
4. Compare weekdays vs weekends

### Model Performance
1. Create scatter plot: actual vs predicted
2. Add reference line: y = x
3. Calculate R² using trend line
4. Color by risk level to see where model struggles

---

## 📱 Publishing to Tableau Server

### Steps:
1. File → Publish Workbook
2. Select Tableau Server/Online
3. Choose project location
4. Set permissions
5. Schedule data refresh (if using live connection)

### Recommendations:
- **Refresh Frequency**: Daily at 2 AM
- **Extract vs Live**: Use extract for better performance
- **Mobile Layout**: Create separate mobile dashboard
- **Alerts**: Set up alerts for risk_score > 90

---

## 🎓 Best Practices

### Performance
1. Use extracts instead of live connections for large datasets
2. Aggregate data at appropriate level (hourly vs daily)
3. Limit number of marks (<10,000 for good performance)
4. Use filters to reduce data volume

### Design
1. Use consistent color scheme across dashboards
2. Add clear titles and descriptions
3. Include data source and last updated timestamp
4. Provide context with reference lines

### Interactivity
1. Add tooltips with relevant details
2. Enable drill-down capabilities
3. Use dashboard actions for cross-filtering
4. Provide export options for users

---

## 📚 Example Use Cases

### 1. Grid Operator Dashboard
**Goal**: Real-time monitoring
**Key Metrics**: Current risk score, grid stress, renewable share
**Refresh**: Every 5 minutes (if real-time data available)

### 2. Planning Dashboard
**Goal**: Long-term capacity planning
**Data**: Monthly/yearly aggregates
**Focus**: Trends, seasonality, growth patterns

### 3. Incident Analysis
**Goal**: Investigate past high-risk events
**Data**: Risk events dataset
**Focus**: Root cause analysis, patterns

### 4. Model Performance Dashboard
**Goal**: Monitor ML model accuracy
**Metrics**: Prediction error, R², feature importance
**Audience**: Data scientists, ML engineers

---

## 🔗 Additional Resources

### Tableau Learning
- [Tableau Training Videos](https://www.tableau.com/learn/training)
- [Tableau Community Forums](https://community.tableau.com/)
- [Tableau Public Gallery](https://public.tableau.com/gallery)

### AGSE Documentation
- `README.md` - Project overview
- `AGSE_README.md` - Product documentation
- `MODEL_TRAINING_ANALYSIS.md` - ML model details
- `data_dictionary.csv` - Column descriptions

---

## ✅ Checklist

Before creating visualizations:
- [ ] Data exported successfully
- [ ] Tableau Desktop installed
- [ ] Data imported and types verified
- [ ] Calculated fields created
- [ ] Color schemes defined
- [ ] Filters and parameters set up
- [ ] Dashboard layout planned
- [ ] Interactive actions configured
- [ ] Performance optimized
- [ ] Published to server (if applicable)

---

**Ready to visualize! 📊**

For questions or issues, refer to the data dictionary or project documentation.


---

## 🔧 Troubleshooting Common Issues

### Issue 1: "Number of Records" Not Showing

**Problem**: Can't find "Number of Records" field in Data pane

**Solutions**:
1. **Check Measures section**: Scroll to bottom of Data pane - Tableau auto-generates this field
2. **Create manually**: 
   - Right-click in Data pane → Create Calculated Field
   - Name: "Record Count"
   - Formula: `1`
   - Click OK
   - Use `SUM(Record Count)` in your visualization

### Issue 2: Date Field Not Recognized

**Problem**: `timestamp` showing as string (ABC icon) instead of date (calendar icon)

**Solutions**:
1. **In Data Source tab**:
   - Click on `timestamp` column header
   - Change data type to "Date & Time"
2. **Create calculated field**:
   - Name: "Timestamp Fixed"
   - Formula: `DATETIME([timestamp])`

### Issue 3: Colors Not Applying to Risk Levels

**Problem**: Custom colors not showing for risk levels

**Solutions**:
1. Right-click on color legend → "Edit Colors"
2. Select each risk level individually
3. Click "Pick Color" and enter hex codes:
   - LOW: `#2ECC71`
   - MODERATE: `#F39C12`
   - HIGH: `#E67E22`
   - CRITICAL: `#E74C3C`
4. Click "Assign Palette" then "OK"

### Issue 4: Performance Issues / Slow Loading

**Problem**: Dashboard loading slowly with 50K+ records

**Solutions**:
1. **Use Data Extract**:
   - Data → Extract Data
   - Save as .hyper file
   - Much faster than live connection
2. **Filter data**:
   - Add date range filter
   - Show only recent data (last 6 months)
3. **Use aggregated datasets**:
   - Use `agse_daily_summary.csv` instead of main dataset
   - Or `agse_monthly_summary.csv` for trends
4. **Limit marks**:
   - Sample data (every Nth point)
   - Use aggregation

### Issue 5: Aggregation Errors

**Problem**: "Cannot mix aggregate and non-aggregate arguments"

**Solutions**:
1. Wrap fields in aggregation:
   - Change `[grid_demand]` to `AVG([grid_demand])`
2. Use LOD expression:
   - `{FIXED : SUM([grid_demand])}`
3. Check calculated fields for mixing aggregated and non-aggregated fields

### Issue 6: Missing Data in Visualizations

**Problem**: Some data points not appearing

**Solutions**:
1. **Check filters**: Remove or adjust date/value filters
2. **Check for NULLs**: 
   - Right-click field → Filter → Special → Non-null
3. **Verify data types**: Ensure numeric fields aren't strings
4. **Check date range**: Expand to include all data

### Issue 7: Dual Axis Not Synchronizing

**Problem**: Two Y-axes have different scales

**Solutions**:
1. Right-click on second Y-axis
2. Select "Synchronize Axis"
3. Both axes will now use same scale

### Issue 8: Pie Chart Showing Wrong Percentages

**Problem**: Percentages don't add up to 100%

**Solutions**:
1. Right-click on the measure in the view
2. Add Table Calculation → Percent of Total
3. Compute Using → Table (across)

### Issue 9: Can't Create Calculated Field

**Problem**: Formula shows error

**Common Fixes**:
- Use square brackets: `[field_name]` not `field_name`
- Check spelling of field names
- Use correct function syntax: `SUM([field])` not `SUM(field)`
- For dates: `DATEPART('hour', [timestamp])`

### Issue 10: Dashboard Not Interactive

**Problem**: Clicking doesn't filter other views

**Solutions**:
1. Dashboard → Actions → Add Action
2. Select "Filter"
3. Choose source and target sheets
4. Set to "Select" or "Hover"

---

## 💡 Quick Tips

### Tip 1: Quick Pie Chart
- Double-click dimension → Tableau auto-creates count
- Change mark type to Pie
- Done!

### Tip 2: Show Me Feature
- Select fields you want to visualize
- Click "Show Me" (top right)
- Tableau suggests best chart types

### Tip 3: Duplicate Sheets Quickly
- Right-click sheet tab → Duplicate
- Modify copy without starting over

### Tip 4: Format All at Once
- Format → Workbook
- Set default fonts, colors, lines
- Applies to all sheets

### Tip 5: Export to PowerPoint
- Dashboard → Export → PowerPoint
- Creates editable slides

---

## 📞 Getting Help

### If You're Stuck:

1. **Check data dictionary**: `data/tableau/data_dictionary.csv`
2. **Review this guide**: Search for your issue above
3. **Tableau Help**: Press F1 in Tableau Desktop
4. **Tableau Community**: https://community.tableau.com/
5. **Sample Data**: Use smaller datasets first to test

### Common Beginner Mistakes:

❌ **Don't**: Drag everything to the view at once  
✅ **Do**: Start with 1-2 fields, build gradually

❌ **Don't**: Use live connection with 50K+ rows  
✅ **Do**: Create extract for better performance

❌ **Don't**: Forget to set data types  
✅ **Do**: Check Data Source tab first

❌ **Don't**: Use default colors for everything  
✅ **Do**: Use meaningful color schemes (risk = red/green)

❌ **Don't**: Create 20 sheets without planning  
✅ **Do**: Sketch dashboard layout first

---

## ✅ Pre-Flight Checklist

Before creating visualizations:

- [ ] Data imported successfully
- [ ] `timestamp` set as Date & Time
- [ ] `risk_level` set as String (dimension)
- [ ] Numeric fields set as Number (measure)
- [ ] Data extract created (for performance)
- [ ] Color palette defined
- [ ] Dashboard layout sketched
- [ ] Filters identified
- [ ] This guide bookmarked!

---

**Need more help?** Check the project documentation or data dictionary for field descriptions and use cases.
