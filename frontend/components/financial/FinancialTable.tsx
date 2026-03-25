'use client';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

interface FinancialTableProps {
  title: string;
  description?: string;
  headers: string[];
  data: Record<string, string[]>;
  highlightLatest?: boolean;
}

export function FinancialTable({ title, description, headers, data, highlightLatest = true }: FinancialTableProps) {
  if (!headers || headers.length === 0 || !data || Object.keys(data).length === 0) {
    return null;
  }

  // Get all metric names (keys from data)
  const metrics = Object.keys(data);

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="min-w-[150px] sticky left-0 bg-background z-10">Metric</TableHead>
                {headers.map((header, idx) => (
                  <TableHead
                    key={idx}
                    className={`text-right min-w-[100px] ${
                      highlightLatest && idx === headers.length - 1 ? 'bg-primary/10 font-semibold' : ''
                    }`}
                  >
                    {header}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {metrics.map((metric, metricIdx) => {
                const values = data[metric] || [];
                return (
                  <TableRow key={metricIdx}>
                    <TableCell className="font-medium sticky left-0 bg-background z-10">
                      {metric.trim()}
                    </TableCell>
                    {headers.map((_, colIdx) => {
                      const value = values[colIdx] || '-';
                      const isLatest = highlightLatest && colIdx === headers.length - 1;
                      return (
                        <TableCell
                          key={colIdx}
                          className={`text-right ${
                            isLatest ? 'bg-primary/5 font-semibold' : ''
                          }`}
                        >
                          {value}
                        </TableCell>
                      );
                    })}
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  );
}

