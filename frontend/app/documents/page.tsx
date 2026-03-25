'use client';

import { useState, useEffect } from 'react';
import { ProtectedRoute } from '@/components/auth/protected-route';
import { Navbar } from '@/components/layout/navbar';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useAppDispatch, useAppSelector } from '@/store/hooks';
import { fetchDocuments, uploadDocument, batchUploadDocuments, processUrl, batchProcessUrls } from '@/store/slices/documentsSlice';
import { useToast } from '@/components/ui/use-toast';
import { useWebSocketForDocuments } from '@/hooks/useWebSocket';
import { Upload, FileText, Link as LinkIcon, CheckCircle2, XCircle, Clock, Loader2 } from 'lucide-react';
import { format } from 'date-fns';

export default function DocumentsPage() {
  const dispatch = useAppDispatch();
  const { documents, loading, uploading } = useAppSelector((state) => state.documents);
  const { toast } = useToast();
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);
  const [urlDialogOpen, setUrlDialogOpen] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [url, setUrl] = useState('');
  const [urlTitle, setUrlTitle] = useState('');
  const [urlDescription, setUrlDescription] = useState('');
  const [urls, setUrls] = useState<Array<{ url: string; title: string; description: string }>>([{ url: '', title: '', description: '' }]);

  // Fetch documents only once on mount
  useEffect(() => {
    dispatch(fetchDocuments());
  }, [dispatch]);

  // Connect WebSocket for all processing documents (exclude failed and completed)
  // WebSocket will handle all real-time updates, no need for polling
  const processingDocs = documents.filter((d) => 
    ['pending', 'processing', 'chunking', 'embedding', 'storing'].includes(d.status) &&
    d.status !== 'failed' && d.status !== 'completed'
  );
  const processingDocIds = processingDocs.map((d) => d.id);
  
  // Connect WebSocket for all processing documents - updates will come via WebSocket
  useWebSocketForDocuments(processingDocIds);

  const handleFileUpload = async () => {
    if (selectedFiles.length === 0) return;

    try {
      if (selectedFiles.length === 1) {
        await dispatch(uploadDocument({ file: selectedFiles[0] })).unwrap();
      } else {
        await dispatch(batchUploadDocuments(selectedFiles)).unwrap();
      }
      toast({
        title: 'Success',
        description: `${selectedFiles.length} file(s) uploaded successfully`,
      });
      setUploadDialogOpen(false);
      setSelectedFiles([]);
      // WebSocket will handle all updates - no need to fetch documents
      // Just add the new document(s) to the list (already done by Redux)
    } catch (error: any) {
      toast({
        title: 'Upload Failed',
        description: error.message || 'Failed to upload files',
        variant: 'destructive',
      });
    }
  };

  const handleUrlProcess = async () => {
    if (!url.trim()) return;

    try {
      await dispatch(processUrl({ url, title: urlTitle, description: urlDescription })).unwrap();
      toast({
        title: 'Success',
        description: 'URL processing started',
      });
      setUrlDialogOpen(false);
      setUrl('');
      setUrlTitle('');
      setUrlDescription('');
      // WebSocket will handle all updates - no need to fetch documents
      // Just add the new document to the list (already done by Redux)
    } catch (error: any) {
      toast({
        title: 'Processing Failed',
        description: error.message || 'Failed to process URL',
        variant: 'destructive',
      });
    }
  };

  const handleBatchUrlProcess = async () => {
    const validUrls = urls.filter((u) => u.url.trim());
    if (validUrls.length === 0) return;

    try {
      await dispatch(
        batchProcessUrls(
          validUrls.map((u) => ({
            source: u.url,
            title: u.title || undefined,
            description: u.description || undefined,
          }))
        )
      ).unwrap();
      toast({
        title: 'Success',
        description: `${validUrls.length} URL(s) processing started`,
      });
      setUrlDialogOpen(false);
      setUrls([{ url: '', title: '', description: '' }]);
      // WebSocket will handle all updates - no need to fetch documents
      // Just add the new documents to the list (already done by Redux)
    } catch (error: any) {
      toast({
        title: 'Processing Failed',
        description: error.message || 'Failed to process URLs',
        variant: 'destructive',
      });
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 className="h-5 w-5 text-green-600" />;
      case 'failed':
        return <XCircle className="h-5 w-5 text-red-600" />;
      case 'pending':
        return <Clock className="h-5 w-5 text-yellow-600" />;
      default:
        return <Loader2 className="h-5 w-5 text-blue-600 animate-spin" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800';
      case 'failed':
        return 'bg-red-100 text-red-800';
      case 'pending':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-blue-100 text-blue-800';
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="container mx-auto px-4 py-8">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Documents</h1>
              <p className="text-gray-600 mt-2">Manage and track your document processing</p>
            </div>
            <div className="flex space-x-2">
              <Dialog open={uploadDialogOpen} onOpenChange={setUploadDialogOpen}>
                <DialogTrigger asChild>
                  <Button>
                    <Upload className="mr-2 h-4 w-4" />
                    Upload Document
                  </Button>
                </DialogTrigger>
                <DialogContent className="sm:max-w-[500px]">
                  <DialogHeader>
                    <DialogTitle>Upload Document</DialogTitle>
                    <DialogDescription>Upload one or multiple files for processing</DialogDescription>
                  </DialogHeader>
                  <div className="space-y-4">
                    <div>
                      <Label htmlFor="file">Select Files</Label>
                      <Input
                        id="file"
                        type="file"
                        multiple
                        onChange={(e) => setSelectedFiles(Array.from(e.target.files || []))}
                        accept=".pdf,.txt,.md,.doc,.docx,.html"
                      />
                      {selectedFiles.length > 0 && (
                        <p className="text-sm text-gray-500 mt-2">{selectedFiles.length} file(s) selected</p>
                      )}
                    </div>
                  </div>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setUploadDialogOpen(false)}>
                      Cancel
                    </Button>
                    <Button onClick={handleFileUpload} disabled={selectedFiles.length === 0 || uploading}>
                      {uploading ? 'Uploading...' : 'Upload'}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>

              <Dialog open={urlDialogOpen} onOpenChange={setUrlDialogOpen}>
                <DialogTrigger asChild>
                  <Button variant="outline">
                    <LinkIcon className="mr-2 h-4 w-4" />
                    Process URL
                  </Button>
                </DialogTrigger>
                <DialogContent className="sm:max-w-[600px]">
                  <DialogHeader>
                    <DialogTitle>Process URL</DialogTitle>
                    <DialogDescription>Process documents from URLs</DialogDescription>
                  </DialogHeader>
                  <Tabs defaultValue="single" className="w-full">
                    <TabsList className="grid w-full grid-cols-2">
                      <TabsTrigger value="single">Single URL</TabsTrigger>
                      <TabsTrigger value="batch">Batch URLs</TabsTrigger>
                    </TabsList>
                    <TabsContent value="single" className="space-y-4">
                      <div>
                        <Label htmlFor="url">URL</Label>
                        <Input id="url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://example.com" />
                      </div>
                      <div>
                        <Label htmlFor="urlTitle">Title (Optional)</Label>
                        <Input id="urlTitle" value={urlTitle} onChange={(e) => setUrlTitle(e.target.value)} />
                      </div>
                      <div>
                        <Label htmlFor="urlDescription">Description (Optional)</Label>
                        <Input id="urlDescription" value={urlDescription} onChange={(e) => setUrlDescription(e.target.value)} />
                      </div>
                      <DialogFooter>
                        <Button variant="outline" onClick={() => setUrlDialogOpen(false)}>
                          Cancel
                        </Button>
                        <Button onClick={handleUrlProcess} disabled={!url.trim() || uploading}>
                          {uploading ? 'Processing...' : 'Process'}
                        </Button>
                      </DialogFooter>
                    </TabsContent>
                    <TabsContent value="batch" className="space-y-4">
                      {urls.map((item, index) => (
                        <div key={index} className="space-y-2 p-4 border rounded">
                          <div>
                            <Label>URL {index + 1}</Label>
                            <Input
                              value={item.url}
                              onChange={(e) => {
                                const newUrls = [...urls];
                                newUrls[index].url = e.target.value;
                                setUrls(newUrls);
                              }}
                              placeholder="https://example.com"
                            />
                          </div>
                          <div>
                            <Label>Title (Optional)</Label>
                            <Input
                              value={item.title}
                              onChange={(e) => {
                                const newUrls = [...urls];
                                newUrls[index].title = e.target.value;
                                setUrls(newUrls);
                              }}
                            />
                          </div>
                          <div>
                            <Label>Description (Optional)</Label>
                            <Input
                              value={item.description}
                              onChange={(e) => {
                                const newUrls = [...urls];
                                newUrls[index].description = e.target.value;
                                setUrls(newUrls);
                              }}
                            />
                          </div>
                        </div>
                      ))}
                      <Button
                        variant="outline"
                        onClick={() => setUrls([...urls, { url: '', title: '', description: '' }])}
                        className="w-full"
                      >
                        Add Another URL
                      </Button>
                      <DialogFooter>
                        <Button variant="outline" onClick={() => setUrlDialogOpen(false)}>
                          Cancel
                        </Button>
                        <Button onClick={handleBatchUrlProcess} disabled={urls.every((u) => !u.url.trim()) || uploading}>
                          {uploading ? 'Processing...' : 'Process All'}
                        </Button>
                      </DialogFooter>
                    </TabsContent>
                  </Tabs>
                </DialogContent>
              </Dialog>
            </div>
          </div>

          {loading ? (
            <div className="text-center py-12">
              <Loader2 className="h-8 w-8 animate-spin mx-auto text-gray-400" />
            </div>
          ) : documents.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center">
                <FileText className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                <p className="text-gray-600">No documents yet. Upload your first document to get started.</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {documents.map((doc) => {
                const progress = doc.total_chunks > 0 ? (doc.processed_chunks / doc.total_chunks) * 100 : 0;
                return (
                  <Card key={doc.id}>
                    <CardHeader>
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <CardTitle className="flex items-center space-x-2">
                            {getStatusIcon(doc.status)}
                            <span>{doc.title || 'Untitled Document'}</span>
                          </CardTitle>
                          <CardDescription className="mt-2">
                            {doc.description || 'No description'}
                          </CardDescription>
                        </div>
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(doc.status)}`}>
                          {doc.status}
                        </span>
                      </div>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-4">
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                          <div>
                            <p className="text-gray-500">Type</p>
                            <p className="font-medium">{doc.source_type}</p>
                          </div>
                          <div>
                            <p className="text-gray-500">Chunks</p>
                            <p className="font-medium">
                              {doc.processed_chunks} / {doc.total_chunks}
                            </p>
                          </div>
                          <div>
                            <p className="text-gray-500">Created</p>
                            <p className="font-medium">{format(new Date(doc.created_at), 'MMM d, yyyy')}</p>
                          </div>
                          <div>
                            <p className="text-gray-500">Retries</p>
                            <p className="font-medium">{doc.retry_count}</p>
                          </div>
                        </div>
                        {doc.status !== 'completed' && doc.status !== 'failed' && (
                          <div>
                            <div className="flex justify-between text-sm mb-2">
                              <span>Processing Progress</span>
                              <span>{Math.round(progress)}%</span>
                            </div>
                            <Progress value={progress} />
                          </div>
                        )}
                        {doc.error && (
                          <div className="p-3 bg-red-50 border border-red-200 rounded text-sm text-red-800">
                            <strong>Error:</strong> {doc.error}
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </ProtectedRoute>
  );
}

