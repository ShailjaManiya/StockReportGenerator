'use client';

import { useState, useEffect } from 'react';
import { ProtectedRoute } from '@/components/auth/protected-route';
import { Navbar } from '@/components/layout/navbar';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { analyzeStock, fetchSavedInsights, deleteInsight, setCurrentInsight } from '@/store/slices/insightsSlice';
import { useToast } from '@/components/ui/use-toast';
import { FinancialTable } from '@/components/financial/FinancialTable';
import { MarkdownViewer } from '@/components/markdown/MarkdownViewer';
import { TrendingUp, Loader2, DollarSign, TrendingDown, BarChart3, Newspaper, Building2, FileText, History, Trash2 } from 'lucide-react';
import { format } from 'date-fns';
import { InsightResponse } from '@/types';

export default function InsightsPage() {
  const dispatch = useAppDispatch();
  const { currentInsight, loading, savedInsights, loadingHistory } = useAppSelector((state) => state.insights);
  const { toast } = useToast();
  const [query, setQuery] = useState('');
  const [ticker, setTicker] = useState('');
  const [activeTab, setActiveTab] = useState('analyze');

  useEffect(() => {
    // Fetch saved insights on mount
    dispatch(fetchSavedInsights({ limit: 100 }));
  }, [dispatch]);

  const handleAnalyze = async () => {
    if (!query.trim()) {
      toast({
        title: 'Error',
        description: 'Please enter a query',
        variant: 'destructive',
      });
      return;
    }

    try {
      await dispatch(analyzeStock({ query, ticker: ticker || undefined })).unwrap();
      toast({
        title: 'Success',
        description: 'Stock analysis completed and saved',
      });
      // Refresh saved insights
      dispatch(fetchSavedInsights({ limit: 100 }));
      setActiveTab('analyze');
    } catch (error: any) {
      toast({
        title: 'Analysis Failed',
        description: error.message || 'Failed to analyze stock',
        variant: 'destructive',
      });
    }
  };

  const handleDeleteInsight = async (insightId: string) => {
    try {
      await dispatch(deleteInsight(insightId)).unwrap();
      toast({
        title: 'Success',
        description: 'Insight deleted',
      });
    } catch (error: any) {
      toast({
        title: 'Delete Failed',
        description: error.message || 'Failed to delete insight',
        variant: 'destructive',
      });
    }
  };

  const handleLoadInsight = (insight: InsightResponse) => {
    dispatch(setCurrentInsight(insight));
    setActiveTab('analyze');
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="container mx-auto px-4 py-8">
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Stock Insights</h1>
            <p className="text-gray-600 mt-2">Get AI-powered analysis of stocks</p>
          </div>

          <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
            <TabsList className="grid w-full grid-cols-2 mb-6">
              <TabsTrigger value="analyze">Analyze Stock</TabsTrigger>
              <TabsTrigger value="history">Saved Insights ({savedInsights.length})</TabsTrigger>
            </TabsList>

            <TabsContent value="analyze" className="space-y-6">
          <Card className="mb-8">
            <CardHeader>
              <CardTitle>Analyze Stock</CardTitle>
              <CardDescription>Enter a query about a stock to get comprehensive analysis</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="query">Query</Label>
                <Input
                  id="query"
                  placeholder="e.g., What is the view on RELIANCE stock?"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </div>
              <div>
                <Label htmlFor="ticker">Ticker Symbol (Optional)</Label>
                <Input
                  id="ticker"
                  placeholder="e.g., RELIANCE"
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value.toUpperCase())}
                />
              </div>
              <Button onClick={handleAnalyze} disabled={loading || !query.trim()}>
                {loading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <TrendingUp className="mr-2 h-4 w-4" />
                    Analyze
                  </>
                )}
              </Button>
            </CardContent>
          </Card>

          {loading && (
            <Card>
              <CardContent className="py-12 text-center">
                <Loader2 className="h-8 w-8 animate-spin mx-auto text-gray-400" />
                <p className="mt-4 text-gray-600">Analyzing stock data...</p>
              </CardContent>
            </Card>
          )}

          {currentInsight && !loading && (
            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <TrendingUp className="h-5 w-5" />
                    <span>Analysis for {currentInsight.ticker}</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <MarkdownViewer content={currentInsight.summary} />
                </CardContent>
              </Card>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <DollarSign className="h-5 w-5" />
                    <span>Price Data</span>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {currentInsight.data.price_data.current_price > 0 ? (
                    <>
                      <div className="flex justify-between">
                        <span className="text-gray-600">Current Price</span>
                        <span className="font-semibold">${currentInsight.data.price_data.current_price.toFixed(2)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">Daily Return</span>
                        <span className={currentInsight.data.price_data.daily_return_pct >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {currentInsight.data.price_data.daily_return_pct >= 0 ? '+' : ''}
                          {currentInsight.data.price_data.daily_return_pct.toFixed(2)}%
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">YTD Return</span>
                        <span className={currentInsight.data.price_data.ytd_return_pct >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {currentInsight.data.price_data.ytd_return_pct >= 0 ? '+' : ''}
                          {currentInsight.data.price_data.ytd_return_pct.toFixed(2)}%
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">Volatility</span>
                        <span className="font-semibold">{(currentInsight.data.price_data.volatility_annualized * 100).toFixed(2)}%</span>
                      </div>
                      {Object.keys(currentInsight.data.price_data.moving_averages).length > 0 && (
                        <div className="mt-4 pt-4 border-t">
                          <p className="text-sm font-medium mb-2">Moving Averages</p>
                          {Object.entries(currentInsight.data.price_data.moving_averages).map(([key, value]) => (
                            <div key={key} className="flex justify-between text-sm">
                              <span className="text-gray-600">{key}</span>
                              <span>${(value as number).toFixed(2)}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </>
                  ) : (
                    <div className="py-4 text-center">
                      <p className="text-sm text-gray-500">Price data is currently unavailable for this stock.</p>
                      <p className="text-xs text-gray-400 mt-2">The analysis below is based on fundamentals and news data.</p>
                    </div>
                  )}
                </CardContent>
              </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center space-x-2">
                      <Building2 className="h-5 w-5" />
                      <span>Fundamentals</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="flex justify-between">
                        <span className="text-gray-600">Name</span>
                        <span className="font-semibold">{currentInsight.data.fundamentals_data.name}</span>
                      </div>
                      {currentInsight.data.fundamentals_data.current_price && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Current Price</span>
                          <span className="font-semibold text-primary">{currentInsight.data.fundamentals_data.current_price}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.sector && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Sector</span>
                          <span>{currentInsight.data.fundamentals_data.sector}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.exchange && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Exchange</span>
                          <span>{currentInsight.data.fundamentals_data.exchange}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.latest_eps && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Latest EPS</span>
                          <span className="font-semibold">₹ {currentInsight.data.fundamentals_data.latest_eps}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.latest_net_profit && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Latest Net Profit</span>
                          <span>₹ {currentInsight.data.fundamentals_data.latest_net_profit} Cr</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.roce && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">ROCE</span>
                          <span className="font-semibold">{currentInsight.data.fundamentals_data.roce}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.market_cap && currentInsight.data.fundamentals_data.market_cap !== 'N/A' && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">Market Cap</span>
                          <span>{currentInsight.data.fundamentals_data.market_cap}</span>
                        </div>
                      )}
                      {currentInsight.data.fundamentals_data.pe_ratio && currentInsight.data.fundamentals_data.pe_ratio !== 'N/A' && (
                        <div className="flex justify-between">
                          <span className="text-gray-600">P/E Ratio</span>
                          <span>{currentInsight.data.fundamentals_data.pe_ratio}</span>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Financial Data Tables */}
              {currentInsight.data.fundamentals_data.raw_financial_data && (
                <div className="space-y-6">
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center space-x-2">
                        <FileText className="h-5 w-5" />
                        <span>Detailed Financial Data</span>
                      </CardTitle>
                      <CardDescription>Comprehensive financial metrics and historical data</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <Tabs defaultValue="quarterly" className="w-full">
                        <TabsList className="grid w-full grid-cols-5">
                          <TabsTrigger value="quarterly">Quarterly</TabsTrigger>
                          <TabsTrigger value="annual">Annual P&L</TabsTrigger>
                          <TabsTrigger value="balance">Balance Sheet</TabsTrigger>
                          <TabsTrigger value="ratios">Ratios</TabsTrigger>
                          <TabsTrigger value="shareholding">Shareholding</TabsTrigger>
                        </TabsList>
                        
                        <TabsContent value="quarterly" className="mt-4">
                          {currentInsight.data.fundamentals_data.raw_financial_data.quarterly_results && (
                            <FinancialTable
                              title="Quarterly Results"
                              description="Quarterly financial performance metrics"
                              headers={currentInsight.data.fundamentals_data.raw_financial_data.quarterly_results.headers || []}
                              data={currentInsight.data.fundamentals_data.raw_financial_data.quarterly_results.data || {}}
                              highlightLatest={true}
                            />
                          )}
                        </TabsContent>
                        
                        <TabsContent value="annual" className="mt-4">
                          {currentInsight.data.fundamentals_data.raw_financial_data.profit_loss && (
                            <FinancialTable
                              title="Annual Profit & Loss Statement"
                              description="Year-over-year financial performance"
                              headers={currentInsight.data.fundamentals_data.raw_financial_data.profit_loss.headers || []}
                              data={currentInsight.data.fundamentals_data.raw_financial_data.profit_loss.data || {}}
                              highlightLatest={true}
                            />
                          )}
                        </TabsContent>
                        
                        <TabsContent value="balance" className="mt-4">
                          {currentInsight.data.fundamentals_data.raw_financial_data.balance_sheet && (
                            <FinancialTable
                              title="Balance Sheet"
                              description="Assets, liabilities, and equity over time"
                              headers={currentInsight.data.fundamentals_data.raw_financial_data.balance_sheet.headers || []}
                              data={currentInsight.data.fundamentals_data.raw_financial_data.balance_sheet.data || {}}
                              highlightLatest={true}
                            />
                          )}
                        </TabsContent>
                        
                        <TabsContent value="ratios" className="mt-4">
                          {currentInsight.data.fundamentals_data.raw_financial_data.ratios && (
                            <FinancialTable
                              title="Financial Ratios"
                              description="Key performance ratios and metrics"
                              headers={currentInsight.data.fundamentals_data.raw_financial_data.ratios.headers || []}
                              data={currentInsight.data.fundamentals_data.raw_financial_data.ratios.data || {}}
                              highlightLatest={true}
                            />
                          )}
                        </TabsContent>
                        
                        <TabsContent value="shareholding" className="mt-4">
                          {currentInsight.data.fundamentals_data.raw_financial_data.shareholding && (
                            <FinancialTable
                              title="Shareholding Pattern"
                              description="Ownership distribution over time"
                              headers={currentInsight.data.fundamentals_data.raw_financial_data.shareholding.headers || []}
                              data={currentInsight.data.fundamentals_data.raw_financial_data.shareholding.data || {}}
                              highlightLatest={true}
                            />
                          )}
                        </TabsContent>
                      </Tabs>
                    </CardContent>
                  </Card>
                </div>
              )}

              {currentInsight.data.news && currentInsight.data.news.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center space-x-2">
                      <Newspaper className="h-5 w-5" />
                      <span>Recent News</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {currentInsight.data.news.map((item, index) => (
                        <div key={index} className="p-4 border rounded-lg">
                          <h4 className="font-semibold mb-2">{item.title}</h4>
                          <p className="text-sm text-gray-600 mb-2">{item.snippet}</p>
                          {item.link && (
                            <a
                              href={item.link}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-sm text-primary hover:underline"
                            >
                              Read more →
                            </a>
                          )}
                          {item.source && (
                            <p className="text-xs text-gray-500 mt-2">Source: {item.source}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
            </TabsContent>

            <TabsContent value="history" className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <History className="h-5 w-5" />
                    <span>Saved Insights History</span>
                  </CardTitle>
                  <CardDescription>View and manage your previously generated stock insights</CardDescription>
                </CardHeader>
                <CardContent>
                  {loadingHistory ? (
                    <div className="text-center py-12">
                      <Loader2 className="h-8 w-8 animate-spin mx-auto text-gray-400" />
                      <p className="mt-4 text-gray-600">Loading saved insights...</p>
                    </div>
                  ) : savedInsights.length === 0 ? (
                    <div className="text-center py-12">
                      <History className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                      <p className="text-gray-600">No saved insights yet.</p>
                      <p className="text-sm text-gray-500 mt-2">Generate an analysis to see it here.</p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {savedInsights.map((insight) => (
                        <Card key={insight.id} className="hover:shadow-md transition-shadow">
                          <CardHeader>
                            <div className="flex items-start justify-between">
                              <div className="flex-1">
                                <CardTitle className="text-lg">{insight.ticker}</CardTitle>
                                <CardDescription className="mt-1">
                                  {insight.query}
                                </CardDescription>
                                {(insight.created_at || insight.generated_at) && (
                                  <p className="text-xs text-gray-500 mt-2">
                                    {format(new Date(insight.created_at || insight.generated_at), 'MMM d, yyyy HH:mm')}
                                  </p>
                                )}
                              </div>
                              <div className="flex space-x-2">
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleLoadInsight(insight)}
                                >
                                  View
                                </Button>
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => insight.id && handleDeleteInsight(insight.id)}
                                  className="text-red-600 hover:text-red-700"
                                >
                                  <Trash2 className="h-4 w-4" />
                                </Button>
                              </div>
                            </div>
                          </CardHeader>
                          <CardContent>
                            <p className="text-sm text-gray-700 line-clamp-3">{insight.summary.substring(0, 200)}...</p>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </ProtectedRoute>
  );
}

