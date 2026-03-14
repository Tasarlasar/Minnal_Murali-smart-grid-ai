#!/usr/bin/env python3
"""
AGSE Response Simulator
Generates automated stabilization recommendations
"""

class ResponseSimulator:
    def __init__(self):
        self.actions = []
    
    def generate_recommendations(self, risk_score, causes, features_dict):
        """Generate stabilization actions based on risk and causes"""
        recommendations = []
        
        # Critical actions for high risk
        if risk_score > 90:
            recommendations.append({
                'action': 'EMERGENCY_LOAD_SHED',
                'priority': 'CRITICAL',
                'description': 'Initiate emergency load shedding protocol',
                'impact': 'Reduce demand by 5-10%'
            })
        
        if risk_score > 75:
            # EV charging management
            ev_load = features_dict.get('EV_load', 0)
            if ev_load > 40:
                recommendations.append({
                    'action': 'DELAY_EV_CHARGING',
                    'priority': 'HIGH',
                    'description': 'Delay non-critical EV charging by 30-60 minutes',
                    'impact': f'Reduce load by ~{ev_load*0.3:.0f} MW'
                })
            
            # Battery storage activation
            recommendations.append({
                'action': 'ACTIVATE_BATTERY_STORAGE',
                'priority': 'HIGH',
                'description': 'Discharge grid-scale battery storage',
                'impact': 'Add 500-1000 MW supply'
            })
            
            # Dynamic pricing
            recommendations.append({
                'action': 'INCREASE_DYNAMIC_PRICE',
                'priority': 'HIGH',
                'description': 'Increase electricity price by 50-100%',
                'impact': 'Reduce demand by 3-5%'
            })
        
        if risk_score > 60:
            # Renewable curtailment check
            renewable_share = features_dict.get('renewable_share', 0)
            if renewable_share < 0.2:
                recommendations.append({
                    'action': 'ACTIVATE_BACKUP_GENERATION',
                    'priority': 'MODERATE',
                    'description': 'Start natural gas peaker plants',
                    'impact': 'Add 200-500 MW supply'
                })
            
            # Demand response
            recommendations.append({
                'action': 'DEMAND_RESPONSE_SIGNAL',
                'priority': 'MODERATE',
                'description': 'Send demand reduction signal to industrial users',
                'impact': 'Reduce demand by 2-4%'
            })
        
        # Preventive actions for moderate risk
        if risk_score > 50:
            recommendations.append({
                'action': 'ALERT_OPERATORS',
                'priority': 'LOW',
                'description': 'Alert grid operators of potential instability',
                'impact': 'Enable manual intervention'
            })
        
        # Cause-specific recommendations
        for cause, severity in causes:
            if "EV charging" in cause and severity == "HIGH":
                recommendations.append({
                    'action': 'SMART_EV_SCHEDULING',
                    'priority': 'MODERATE',
                    'description': 'Optimize EV charging schedule',
                    'impact': 'Flatten load curve'
                })
            
            if "renewable" in cause.lower() and "Low" in cause:
                recommendations.append({
                    'action': 'INCREASE_CONVENTIONAL_GENERATION',
                    'priority': 'MODERATE',
                    'description': 'Ramp up conventional power plants',
                    'impact': 'Compensate for renewable shortfall'
                })
        
        return recommendations if recommendations else [{
            'action': 'MONITOR',
            'priority': 'LOW',
            'description': 'Continue normal monitoring',
            'impact': 'No action required'
        }]
    
    def simulate_impact(self, current_stress, recommendations):
        """Simulate impact of recommendations"""
        stress_reduction = 0
        
        for rec in recommendations:
            if rec['action'] == 'DELAY_EV_CHARGING':
                stress_reduction += 500
            elif rec['action'] == 'ACTIVATE_BATTERY_STORAGE':
                stress_reduction += 750
            elif rec['action'] == 'INCREASE_DYNAMIC_PRICE':
                stress_reduction += 1500
            elif rec['action'] == 'DEMAND_RESPONSE_SIGNAL':
                stress_reduction += 1000
            elif rec['action'] == 'EMERGENCY_LOAD_SHED':
                stress_reduction += 3000
        
        projected_stress = max(0, current_stress - stress_reduction)
        return projected_stress, stress_reduction
