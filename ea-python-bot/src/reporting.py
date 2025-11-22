import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime

class Reporting:
    def __init__(self, config):
        self.config = config
    
    def generate_backtest_report(self, results, output_dir='reports'):
        """Generate a comprehensive backtest report"""
        if not results:
            return None
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate timestamp for report files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate equity curve plot
        equity_curve_path = os.path.join(output_dir, f"equity_curve_{timestamp}.png")
        self.plot_equity_curve(results['equity_curve'], equity_curve_path)
        
        # Generate trade analysis
        trade_analysis_path = os.path.join(output_dir, f"trade_analysis_{timestamp}.csv")
        self.analyze_trades(results['trades'], trade_analysis_path)
        
        # Generate monthly returns
        monthly_returns_path = os.path.join(output_dir, f"monthly_returns_{timestamp}.png")
        self.plot_monthly_returns(results['equity_curve'], monthly_returns_path)
        
        # Generate drawdown chart
        drawdown_path = os.path.join(output_dir, f"drawdown_{timestamp}.png")
        self.plot_drawdown(results['equity_curve'], drawdown_path)
        
        # Generate summary report
        summary_path = os.path.join(output_dir, f"summary_{timestamp}.txt")
        self.generate_summary(results, summary_path)
        
        return {
            'equity_curve': equity_curve_path,
            'trade_analysis': trade_analysis_path,
            'monthly_returns': monthly_returns_path,
            'drawdown': drawdown_path,
            'summary': summary_path
        }
    
    def plot_equity_curve(self, equity_curve, output_path):
        """Plot equity curve"""
        plt.figure(figsize=(12, 6))
        plt.plot(equity_curve.index, equity_curve.values)
        plt.title('Equity Curve')
        plt.xlabel('Date')
        plt.ylabel('Equity')
        plt.grid(True)
        plt.savefig(output_path)
        plt.close()
    
    def analyze_trades(self, trades, output_path):
        """Analyze trades and save to CSV"""
        if not trades:
            return
        
        df = pd.DataFrame(trades)
        df.to_csv(output_path, index=False)
    
    def plot_monthly_returns(self, equity_curve, output_path):
        """Plot monthly returns"""
        # Resample to monthly and calculate returns
        monthly = equity_curve.resample('M').last()
        monthly_returns = monthly.pct_change().dropna()
        
        plt.figure(figsize=(12, 6))
        monthly_returns.plot(kind='bar')
        plt.title('Monthly Returns')
        plt.xlabel('Month')
        plt.ylabel('Return')
        plt.grid(True)
        plt.savefig(output_path)
        plt.close()
    
    def plot_drawdown(self, equity_curve, output_path):
        """Plot drawdown"""
        # Calculate drawdown
        peak = equity_curve.expanding().max()
        drawdown = (equity_curve - peak) / peak
        
        plt.figure(figsize=(12, 6))
        plt.fill_between(drawdown.index, drawdown.values, 0, color='red')
        plt.title('Drawdown')
        plt.xlabel('Date')
        plt.ylabel('Drawdown')
        plt.grid(True)
        plt.savefig(output_path)
        plt.close()
    
    def generate_summary(self, results, output_path):
        """Generate summary report"""
        if not results:
            return
        
        equity_curve = results['equity_curve']
        trades = results['trades']
        risk_metrics = results['risk_metrics']
        
        # Calculate additional metrics
        total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0] - 1) * 100
        
        # Calculate CAGR
        days = (equity_curve.index[-1] - equity_curve.index[0]).days
        years = days / 365.25
        cagr = ((equity_curve.iloc[-1] / equity_curve.iloc[0]) ** (1/years) - 1) * 100
        
        # Calculate Sharpe ratio (assuming 0% risk-free rate)
        daily_returns = equity_curve.pct_change().dropna()
        sharpe_ratio = daily_returns.mean() / daily_returns.std() * np.sqrt(252) if daily_returns.std() != 0 else 0
        
        # Calculate maximum drawdown
        peak = equity_curve.expanding().max()
        drawdown = (equity_curve - peak) / peak
        max_drawdown = drawdown.min() * 100
        
        # Calculate profit factor
        if trades:
            trades_df = pd.DataFrame(trades)
            gross_profit = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
            gross_loss = abs(trades_df[trades_df['pnl'] < 0]['pnl'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss != 0 else float('inf')
        else:
            profit_factor = 0
        
        # Write summary to file
        with open(output_path, 'w') as f:
            f.write("BACKTEST SUMMARY REPORT\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Initial Equity: ${self.config['trading']['initial_equity']:,.2f}\n")
            f.write(f"Final Equity: ${equity_curve.iloc[-1]:,.2f}\n")
            f.write(f"Total Return: {total_return:.2f}%\n")
            f.write(f"CAGR: {cagr:.2f}%\n")
            f.write(f"Sharpe Ratio: {sharpe_ratio:.2f}\n")
            f.write(f"Maximum Drawdown: {max_drawdown:.2f}%\n")
            f.write(f"Profit Factor: {profit_factor:.2f}\n\n")
            
            if risk_metrics:
                f.write("RISK METRICS\n")
                f.write("-" * 50 + "\n")
                f.write(f"Total Trades: {risk_metrics.get('total_trades', 0)}\n")
                f.write(f"Winning Trades: {risk_metrics.get('winning_trades', 0)}\n")
                f.write(f"Losing Trades: {risk_metrics.get('losing_trades', 0)}\n")
                f.write(f"Win Rate: {risk_metrics.get('win_rate', 0):.2%}\n")
                f.write(f"Average Win: ${risk_metrics.get('avg_win', 0):.2f}\n")
                f.write(f"Average Loss: ${risk_metrics.get('avg_loss', 0):.2f}\n")