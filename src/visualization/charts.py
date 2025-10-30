"""
Chart generation for host data visualization
"""

import os
from datetime import datetime, timezone
from typing import List, Dict, Any
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from ..data_models.host import UnifiedHost


class ChartGenerator:
    """Generates charts and visualizations for host data"""
    
    # Chart configuration constants
    CHART_HEIGHT_SMALL = 400
    CHART_HEIGHT_MEDIUM = 500
    CHART_HEIGHT_LARGE = 800
    HOST_AGE_THRESHOLD_DAYS = 30
    
    # Default values for missing data
    DEFAULT_OS_NAME = "Unknown"
    DEFAULT_VENDOR = "Unknown"
    DEFAULT_CLOUD_PROVIDER = "On-Premise"
    
    def __init__(self, charts_dir: str = "./charts"):
        """Initialize the chart generator with output directory.
        
        Args:
            charts_dir: Directory where chart files will be saved
        """
        self.charts_dir = charts_dir
        os.makedirs(charts_dir, exist_ok=True)
    
    def create_os_distribution_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create OS distribution pie chart"""
        if not hosts:
            return ""
        
        os_counts = {}
        for host in hosts:
            os_name = host.os_name or self.DEFAULT_OS_NAME
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
        
        fig = px.pie(
            values=list(os_counts.values()),
            names=list(os_counts.keys()),
            title="Real-Time: Host Distribution by Operating System",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=self.CHART_HEIGHT_MEDIUM)
        
        filename = os.path.join(self.charts_dir, "os_distribution_realtime.html")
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
        
        new_hosts = sum(1 for age in host_ages if age <= self.HOST_AGE_THRESHOLD_DAYS)
        old_hosts = sum(1 for age in host_ages if age > self.HOST_AGE_THRESHOLD_DAYS)
        
        categories = [f"New Hosts (≤{self.HOST_AGE_THRESHOLD_DAYS} days)", f"Old Hosts (>{self.HOST_AGE_THRESHOLD_DAYS} days)"]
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
            title="Real-Time: Host Distribution by Age (Last Seen)",
            xaxis_title="Host Age Category",
            yaxis_title="Number of Hosts",
            height=self.CHART_HEIGHT_SMALL
        )
        
        filename = os.path.join(self.charts_dir, "host_age_analysis_realtime.html")
        fig.write_html(filename)
        
        return filename
    
    def create_vendor_distribution_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create vendor distribution chart"""
        if not hosts:
            return ""
        
        vendor_counts = {}
        for host in hosts:
            vendor = host.vendor or self.DEFAULT_VENDOR
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
        
        # Generate a distinct color for each vendor to ensure the chart is always readable
        vendor_keys = list(vendor_counts.keys())
        # Cycle through Plotly qualitative palette if we have more vendors than colours available
        palette = px.colors.qualitative.Safe
        color_map = {vendor: palette[i % len(palette)] for i, vendor in enumerate(vendor_keys)}
        fig = px.bar(
            x=vendor_keys,
            y=[vendor_counts[v] for v in vendor_keys],
            title="Real-Time: Host Distribution by Vendor",
            color=vendor_keys,
            color_discrete_map=color_map
        )
        
        fig.update_layout(
            xaxis_title="Vendor",
            yaxis_title="Number of Hosts",
            height=self.CHART_HEIGHT_SMALL
        )
        
        filename = os.path.join(self.charts_dir, "vendor_distribution_realtime.html")
        fig.write_html(filename)
        
        return filename
    
    def create_cloud_provider_chart(self, hosts: List[UnifiedHost]) -> str:
        """Create cloud provider distribution chart"""
        if not hosts:
            return ""
        
        cloud_counts = {}
        for host in hosts:
            provider = host.cloud_provider or self.DEFAULT_CLOUD_PROVIDER
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        fig = px.pie(
            values=list(cloud_counts.values()),
            names=list(cloud_counts.keys()),
            title="Real-Time: Host Distribution by Cloud Provider",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=self.CHART_HEIGHT_MEDIUM)
        
        filename = os.path.join(self.charts_dir, "cloud_provider_distribution_realtime.html")
        fig.write_html(filename)
        
        return filename
    
    def create_realtime_dashboard(self, hosts: List[UnifiedHost]) -> str:
        """Create a comprehensive real-time dashboard with multiple charts"""
        if not hosts:
            return ""
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "Real-Time: OS Distribution",
                "Real-Time: Host Age Analysis", 
                "Real-Time: Vendor Distribution",
                "Real-Time: Cloud Provider Distribution"
            ),
            specs=[[{"type": "pie"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "pie"}]]
        )
        
        # OS Distribution
        os_counts = {}
        for host in hosts:
            os_name = host.os_name or self.DEFAULT_OS_NAME
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
        
        fig.add_trace(
            go.Pie(labels=list(os_counts.keys()), values=list(os_counts.values())),
            row=1, col=1
        )
        
        # Host Age Analysis
        now = datetime.now(timezone.utc)
        host_ages = [(now - host.last_seen).days for host in hosts]
        new_hosts = sum(1 for age in host_ages if age <= self.HOST_AGE_THRESHOLD_DAYS)
        old_hosts = sum(1 for age in host_ages if age > self.HOST_AGE_THRESHOLD_DAYS)
        
        fig.add_trace(
            go.Bar(x=[f"New (≤{self.HOST_AGE_THRESHOLD_DAYS}d)", f"Old (>{self.HOST_AGE_THRESHOLD_DAYS}d)"], y=[new_hosts, old_hosts]),
            row=1, col=2
        )
        
        # Vendor Distribution
        vendor_counts = {}
        for host in hosts:
            vendor = host.vendor or self.DEFAULT_VENDOR
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
        
        # Generate color mapping for vendor distribution
        vendor_keys = list(vendor_counts.keys())
        palette = px.colors.qualitative.Safe
        color_map = {vendor: palette[i % len(palette)] for i, vendor in enumerate(vendor_keys)}
        
        # Use the same dynamic colour mapping in the dashboard view
        fig.add_trace(
            go.Bar(
                x=list(vendor_counts.keys()),
                y=list(vendor_counts.values()),
                marker_color=[color_map[v] for v in vendor_counts.keys()]
            ),
            row=2, col=1
        )
        
        # Cloud Provider Distribution
        cloud_counts = {}
        for host in hosts:
            provider = host.cloud_provider or self.DEFAULT_CLOUD_PROVIDER
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        fig.add_trace(
            go.Pie(labels=list(cloud_counts.keys()), values=list(cloud_counts.values())),
            row=2, col=2
        )
        
        fig.update_layout(height=self.CHART_HEIGHT_LARGE, title_text="Real-Time Host Data Dashboard")
        
        # Save dashboard
        filename = os.path.join(self.charts_dir, "dashboard_realtime.html")
        fig.write_html(filename)
        
        return filename

    # Time-series visualization methods
    def create_host_count_trend_chart(self, historical_data: List[Dict[str, Any]]) -> str:
        """Create time-series chart showing host count trends over time"""
        if not historical_data:
            return ""
        
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame(historical_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        fig = go.Figure()
        
        # Add line for total hosts
        fig.add_trace(go.Scatter(
            x=df['date'],
            y=df['total_hosts'],
            mode='lines+markers',
            name='Total Hosts',
            line=dict(color='#1f77b4', width=3)
        ))
        
        # Add lines for vendor-specific counts if available
        if 'qualys_hosts' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=df['qualys_hosts'],
                mode='lines+markers',
                name='Qualys Hosts',
                line=dict(color='#FF6B6B', width=2)
            ))
        
        if 'crowdstrike_hosts' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=df['crowdstrike_hosts'],
                mode='lines+markers',
                name='CrowdStrike Hosts',
                line=dict(color='#4ECDC4', width=2)
            ))
        
        if 'tenable_hosts' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=df['tenable_hosts'],
                mode='lines+markers',
                name='Tenable Hosts',
                line=dict(color='#95D5B2', width=2)
            ))
        
        fig.update_layout(
            title="Time-Series: Host Count Trends Over Time",
            xaxis_title="Date",
            yaxis_title="Number of Hosts",
            height=self.CHART_HEIGHT_SMALL,
            hovermode='x unified'
        )
        
        filename = os.path.join(self.charts_dir, "host_count_trend.html")
        fig.write_html(filename)
        
        return filename
    
    def create_os_distribution_trend_chart(self, historical_data: List[Dict[str, Any]]) -> str:
        """Create time-series chart showing OS distribution changes over time"""
        if not historical_data:
            return ""
        
        df = pd.DataFrame(historical_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Get unique OS types
        os_types = set()
        for os_dist in df['os_distribution']:
            if isinstance(os_dist, dict):
                os_types.update(os_dist.keys())
        
        fig = go.Figure()
        
        for os_type in sorted(os_types):
            os_counts = []
            for _, row in df.iterrows():
                os_dist = row['os_distribution']
                if isinstance(os_dist, dict):
                    os_counts.append(os_dist.get(os_type, 0))
                else:
                    os_counts.append(0)
            
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=os_counts,
                mode='lines+markers',
                name=os_type,
                stackgroup='one'
            ))
        
        fig.update_layout(
            title="Time-Series: OS Distribution Trends Over Time",
            xaxis_title="Date",
            yaxis_title="Number of Hosts",
            height=self.CHART_HEIGHT_SMALL,
            hovermode='x unified'
        )
        
        filename = os.path.join(self.charts_dir, "os_distribution_trend.html")
        fig.write_html(filename)
        
        return filename
    
    def create_vendor_distribution_trend_chart(self, historical_data: List[Dict[str, Any]]) -> str:
        """Create time-series chart showing vendor distribution changes over time"""
        if not historical_data:
            return ""
        
        df = pd.DataFrame(historical_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Get unique vendors
        vendors = set()
        for vendor_dist in df['vendor_distribution']:
            if isinstance(vendor_dist, dict):
                vendors.update(vendor_dist.keys())
        
        fig = go.Figure()
        
        for vendor in sorted(vendors):
            vendor_counts = []
            for _, row in df.iterrows():
                vendor_dist = row['vendor_distribution']
                if isinstance(vendor_dist, dict):
                    vendor_counts.append(vendor_dist.get(vendor, 0))
                else:
                    vendor_counts.append(0)
            
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=vendor_counts,
                mode='lines+markers',
                name=vendor,
                line=dict(width=2)
            ))
        
        fig.update_layout(
            title="Time-Series: Vendor Distribution Trends Over Time",
            xaxis_title="Date",
            yaxis_title="Number of Hosts",
            height=self.CHART_HEIGHT_SMALL,
            hovermode='x unified'
        )
        
        filename = os.path.join(self.charts_dir, "vendor_distribution_trend.html")
        fig.write_html(filename)
        
        return filename
    
    def create_deduplication_trend_chart(self, historical_data: List[Dict[str, Any]]) -> str:
        """Create time-series chart showing deduplication statistics over time"""
        if not historical_data:
            return ""
        
        df = pd.DataFrame(historical_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        fig = go.Figure()
        
        # Add deduplication rate line
        if 'deduplication_rate' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=df['deduplication_rate'],
                mode='lines+markers',
                name='Deduplication Rate (%)',
                line=dict(color='#FF6B6B', width=3),
                yaxis='y'
            ))
        
        # Add total hosts line
        if 'total_hosts' in df.columns:
            fig.add_trace(go.Scatter(
                x=df['date'],
                y=df['total_hosts'],
                mode='lines+markers',
                name='Total Hosts',
                line=dict(color='#4ECDC4', width=2),
                yaxis='y2'
            ))
        
        fig.update_layout(
            title="Time-Series: Deduplication Performance Over Time",
            xaxis_title="Date",
            yaxis=dict(title="Deduplication Rate (%)", side="left"),
            yaxis2=dict(title="Number of Hosts", side="right", overlaying="y"),
            height=self.CHART_HEIGHT_SMALL,
            hovermode='x unified'
        )
        
        filename = os.path.join(self.charts_dir, "deduplication_trend.html")
        fig.write_html(filename)
        
        return filename
    
    def create_timeseries_dashboard(self, historical_data: List[Dict[str, Any]]) -> str:
        """Create a comprehensive time-series dashboard with multiple charts"""
        if not historical_data:
            return ""
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "Host Count Trends",
                "OS Distribution Trends", 
                "Vendor Distribution Trends",
                "Deduplication Performance"
            ),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": True}]]
        )
        
        df = pd.DataFrame(historical_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Host Count Trends
        if 'total_hosts' in df.columns:
            fig.add_trace(
                go.Scatter(x=df['date'], y=df['total_hosts'], mode='lines+markers', name='Total Hosts'),
                row=1, col=1
            )
        
        # OS Distribution Trends (simplified - just show top 3 OS types)
        if 'os_distribution' in df.columns:
            os_types = set()
            for os_dist in df['os_distribution']:
                if isinstance(os_dist, dict):
                    os_types.update(os_dist.keys())
            
            top_os = sorted(os_types)[:3]  # Top 3 OS types
            for os_type in top_os:
                os_counts = []
                for _, row in df.iterrows():
                    os_dist = row['os_distribution']
                    if isinstance(os_dist, dict):
                        os_counts.append(os_dist.get(os_type, 0))
                    else:
                        os_counts.append(0)
                
                fig.add_trace(
                    go.Scatter(x=df['date'], y=os_counts, mode='lines+markers', name=f'OS: {os_type}'),
                    row=1, col=2
                )
        
        # Vendor Distribution Trends
        if 'vendor_distribution' in df.columns:
            vendors = set()
            for vendor_dist in df['vendor_distribution']:
                if isinstance(vendor_dist, dict):
                    vendors.update(vendor_dist.keys())
            
            for vendor in sorted(vendors):
                vendor_counts = []
                for _, row in df.iterrows():
                    vendor_dist = row['vendor_distribution']
                    if isinstance(vendor_dist, dict):
                        vendor_counts.append(vendor_dist.get(vendor, 0))
                    else:
                        vendor_counts.append(0)
                
                fig.add_trace(
                    go.Scatter(x=df['date'], y=vendor_counts, mode='lines+markers', name=f'Vendor: {vendor}'),
                    row=2, col=1
                )
        
        # Deduplication Performance
        if 'deduplication_rate' in df.columns:
            fig.add_trace(
                go.Scatter(x=df['date'], y=df['deduplication_rate'], mode='lines+markers', name='Deduplication Rate (%)'),
                row=2, col=2, secondary_y=False
            )
        
        if 'total_hosts' in df.columns:
            fig.add_trace(
                go.Scatter(x=df['date'], y=df['total_hosts'], mode='lines+markers', name='Total Hosts'),
                row=2, col=2, secondary_y=True
            )
        
        fig.update_layout(height=self.CHART_HEIGHT_LARGE, title_text="Time-Series Host Data Dashboard")
        
        # Update y-axis labels
        fig.update_yaxes(title_text="Number of Hosts", row=1, col=1)
        fig.update_yaxes(title_text="Number of Hosts", row=1, col=2)
        fig.update_yaxes(title_text="Number of Hosts", row=2, col=1)
        fig.update_yaxes(title_text="Deduplication Rate (%)", row=2, col=2, secondary_y=False)
        fig.update_yaxes(title_text="Number of Hosts", row=2, col=2, secondary_y=True)
        
        # Save dashboard
        filename = os.path.join(self.charts_dir, "dashboard_timeseries.html")
        fig.write_html(filename)
        
        return filename
    
    def generate_all_charts(self, hosts: List[UnifiedHost]) -> Dict[str, str]:
        """Generate all real-time charts and return file paths"""
        return {
            "os_distribution_realtime": self.create_os_distribution_chart(hosts),
            "host_age_analysis_realtime": self.create_host_age_chart(hosts),
            "vendor_distribution_realtime": self.create_vendor_distribution_chart(hosts),
            "cloud_provider_distribution_realtime": self.create_cloud_provider_chart(hosts),
            "dashboard_realtime": self.create_realtime_dashboard(hosts)
        }
    
    def generate_timeseries_charts(self, historical_data: List[Dict[str, Any]]) -> Dict[str, str]:
        """Generate all time-series charts and return file paths"""
        return {
            "host_count_trend": self.create_host_count_trend_chart(historical_data),
            "os_distribution_trend": self.create_os_distribution_trend_chart(historical_data),
            "vendor_distribution_trend": self.create_vendor_distribution_trend_chart(historical_data),
            "deduplication_trend": self.create_deduplication_trend_chart(historical_data),
            "dashboard_timeseries": self.create_timeseries_dashboard(historical_data)
        } 