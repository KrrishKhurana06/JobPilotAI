import React, { useState } from 'react';
import { FileText, Upload, Cloud, Folder, Check, X } from 'lucide-react';
import { useApi } from '../hooks/useApi';

export default function Resumes() {
  const { resumes, uploadResume, loading } = useApi();
  const [uploading, setUploading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  interface UploadResult { success: boolean; data?: unknown; error?: string }
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && (file.type === 'application/pdf' || file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')) {
      setSelectedFile(file);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('upload_file', selectedFile);
    formData.append('title', selectedFile.name.replace(/\.[^/.]+$/, ""));
    formData.append('is_master', 'true');

    try {
      const result = await uploadResume(formData);
      setUploadResult({ success: true, data: result });
      setSelectedFile(null);
    } catch (error: any) {
      setUploadResult({ success: false, error: error?.message || 'Upload failed' });
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    // Delete implementation
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Resume Management</h1>
          <p className="text-muted-foreground mt-1">
            Upload and manage your resumes
          </p>
        </div>
      </div>

      {/* Upload Section */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h3 className="text-lg font-semibold text-foreground mb-4">Upload New Resume</h3>

        <div className="border-2 border-dashed border-border rounded-lg p-8 text-center">
          <Upload className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <p className="text-muted-foreground mb-4">
            Upload PDF or DOCX files. Max size: 10MB
          </p>

          <input
            type="file"
            accept=".pdf,.docx"
            onChange={handleFileSelect}
            className="hidden"
            id="resume-upload"
          />

          <label
            htmlFor="resume-upload"
            className="inline-flex items-center justify-center px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors cursor-pointer"
          >
            <Cloud className="h-4 w-4 mr-2" />
            Choose File
          </label>

          {selectedFile && (
            <div className="mt-4 p-4 bg-background rounded-lg inline-flex items-center gap-3">
              <FileText className="h-5 w-5 text-muted-foreground" />
              <div>
                <p className="font-medium text-foreground">{selectedFile.name}</p>
                <p className="text-sm text-muted-foreground">
                  {(selectedFile.size / 1024).toFixed(1)} KB
                </p>
              </div>
            </div>
          )}

          {selectedFile && (
            <div className="mt-4 flex gap-3 justify-center">
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="flex items-center px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors"
              >
                {uploading ? 'Uploading...' : 'Upload'}
              </button>
              <button
                onClick={() => setSelectedFile(null)}
                className="px-4 py-2 bg-border text-muted-foreground rounded-lg hover:bg-background transition-colors"
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Resumes List */}
      <div>
        <h3 className="text-lg font-semibold text-foreground mb-4">Your Resumes</h3>

        {loading ? (
          <div className="text-center py-8">
            <div className="animate-pulse text-muted-foreground">Loading resumes...</div>
          </div>
        ) : resumes && resumes.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {resumes.map((resume: any) => (
              <div key={resume.id} className="bg-surface border border-border rounded-lg p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <h4 className="font-medium text-foreground">{resume.title}</h4>
                    <p className="text-sm text-muted-foreground">
                      {resume.file_type?.toUpperCase()} â€¢ v{resume.version}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Created: {new Date(resume.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  {resume.is_master && (
                    <span className="px-2 py-0.5 text-xs font-medium bg-primary/10 text-primary rounded">
                      Master
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-12 bg-surface border border-border rounded-lg">
            <FileText className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
            <p className="text-muted-foreground">No resumes uploaded yet</p>
          </div>
        )}
      </div>

      {/* Upload Result */}
      {uploadResult && (
        <div className={`p-4 rounded-lg ${uploadResult.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'}`}>
          <div className="flex items-center gap-3">
            {uploadResult.success ? (
              <Check className="h-5 w-5 text-green-500" />
            ) : (
              <X className="h-5 w-5 text-red-500" />
            )}
            <div>
              {uploadResult.success ? (
                <p className="font-medium text-green-700">Upload successful!</p>
              ) : (
                <p className="font-medium text-red-700">Upload failed: {uploadResult.error}</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
