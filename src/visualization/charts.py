"""
Chart generation for host data visualization
"""

import os
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from ..data_models.host import UnifiedHost


class ChartGenerator:
    """Generates charts and visualizations for host data"""
    
    def __init__(self, charts_dir: str = "./charts"):
        self.charts_dir = charts_dir
        os.makedirs(charts_dir, exist_ok=True)
    
    def create_os_distribution_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create OS distribution pie chart"""
        if not hosts:
            return ""
        
        os_counts = {}
        for host in hosts:
            os_name = host.os_name or "Unknown"
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
        
        fig = px.pie(
            values=list(os_counts.values()),
            names=list(os_counts.keys()),
            title="Host Distribution by Operating System",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=500)
        
        filename = os.path.join(self.charts_dir, "os_distribution.html")
        fig.write_html(filename)
        
        return filename
    
    def create_host_age_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create host age analysis chart"""
        if not hosts:
            return ""
        
        now = datetime.now(timezone.utc)
        host_ages = []
        
        for host in hosts:
            days_since_last_seen = (now - host.last_seen).days
            host_ages.append(days_since_last_seen)
        
        new_hosts = sum(1 for age in host_ages if age <= 30)
        old_hosts = sum(1 for age in host_ages if age > 30)
        
        categories = ["New Hosts (≤30 days)", "Old Hosts (>30 days)"]
        counts = [new_hosts, old_hosts]
        
        fig = go.Figure(data=[
            go.Bar(
                x=categories,
                y=counts,
                marker_color=['#2E8B57', '#CD5C5C'],
                text=counts,
                textposition='auto'
            )
        ])
        
        fig.update_layout(
            title="Host Distribution by Age (Last Seen)",
            xaxis_title="Host Age Category",
            yaxis_title="Number of Hosts",
            height=400
        )
        
        filename = os.path.join(self.charts_dir, "host_age_analysis.html")
        fig.write_html(filename)
        
        return filename
    
    def create_vendor_distribution_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create vendor distribution chart"""
        if not hosts:
            return ""
        
        vendor_counts = {}
        for host in hosts:
            vendor = host.vendor or "Unknown"
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
        
        fig = px.bar(
            x=list(vendor_counts.keys()),
            y=list(vendor_counts.values()),
            title="Host Distribution by Vendor",
            color=list(vendor_counts.keys()),
            color_discrete_map={
                'qualys': '#FF6B6B',
                'crowdstrike': '#4ECDC4',
                'qualys+crowdstrike': '#45B7D1'
            }
        )
        
        fig.update_layout(
            xaxis_title="Vendor",
            yaxis_title="Number of Hosts",
            height=400
        )
        
        filename = os.path.join(self.charts_dir, "vendor_distribution.html")
        fig.write_html(filename)
        
        return filename
    
    def create_cloud_provider_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create cloud provider distribution chart"""
        if not hosts:
            return ""
        
        cloud_counts = {}
        for host in hosts:
            provider = host.cloud_provider or "On-Premise"
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        fig = px.pie(
            values=list(cloud_counts.values()),
            names=list(cloud_counts.keys()),
            title="Host Distribution by Cloud Provider",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=500)
        
        filename = os.path.join(self.charts_dir, "cloud_provider_distribution.html")
        fig.write_html(filename)
        
        return filename
    
    def create_dashboard(self, hosts: List[UnifiedHost]) -> str:
        """Create a comprehensive dashboard with multiple charts"""
        if not hosts:
            return ""
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "OS Distribution",
                "Host Age Analysis", 
                "Vendor Distribution",
                "Cloud Provider Distribution"
            ),
            specs=[[{"type": "pie"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "pie"}]]
        )
        
        # OS Distribution
        os_counts = {}
        for host in hosts:
            os_name = host.os_name or "Unknown"
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
        
        fig.add_trace(
            go.Pie(labels=list(os_counts.keys()), values=list(os_counts.values())),
            row=1, col=1
        )
        
        # Host Age Analysis
        now = datetime.now(timezone.utc)
        host_ages = [(now - host.last_seen).days for host in hosts]
        new_hosts = sum(1 for age in host_ages if age <= 30)
        old_hosts = sum(1 for age in host_ages if age > 30)
        
        fig.add_trace(
            go.Bar(x=["New (≤30d)", "Old (>30d)"], y=[new_hosts, old_hosts]),
            row=1, col=2
        )
        
        # Vendor Distribution
        vendor_counts = {}
        for host in hosts:
            vendor = host.vendor or "Unknown"
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
        
        fig.add_trace(
            go.Bar(x=list(vendor_counts.keys()), y=list(vendor_counts.values())),
            row=2, col=1
        )
        
        # Cloud Provider Distribution
        cloud_counts = {}
        for host in hosts:
            provider = host.cloud_provider or "On-Premise"
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        fig.add_trace(
            go.Pie(labels=list(cloud_counts.keys()), values=list(cloud_counts.values())),
            row=2, col=2
        )
        
        fig.update_layout(height=800, title_text="Host Data Dashboard")
        
        # Save dashboard
        filename = os.path.join(self.charts_dir, "dashboard.html")
        fig.write_html(filename)
        
        return filename
    
    def generate_all_charts(self, hosts: List[UnifiedHost]) -> Dict[str, str]:
        """Generate all charts and return file paths"""
        return {
            "os_distribution": self.create_os_distribution_chart(hosts),
            "host_age_analysis": self.create_host_age_chart(hosts),
            "vendor_distribution": self.create_vendor_distribution_chart(hosts),
            "cloud_provider_distribution": self.create_cloud_provider_chart(hosts),
            "dashboard": self.create_dashboard(hosts)
        } 