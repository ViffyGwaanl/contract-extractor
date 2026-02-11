// UploadView.swift
// 上传视图

import SwiftUI
import PhotosUI

struct UploadView: View {
    @Environment(\.dismiss) var dismiss
    let onUploadComplete: (UploadResponse) -> Void
    
    @State private var selectedFileURL: URL?
    @State private var isUploading = false
    @State private var uploadProgress = 0.0
    @State private var errorMessage = ""
    @State private var showingFilePicker = false
    @State private var showingImagePicker = false
    @State private var selectedItem: PhotosPickerItem?
    
    var body: some View {
        NavigationView {
            VStack(spacing: 30) {
                // 上传区域
                VStack(spacing: 16) {
                    Image(systemName: selectedFileURL == nil ? "doc.badge.plus" : "doc.fill")
                        .font(.system(size: 60))
                        .foregroundColor(Color(red: 0.79, green: 0.72, blue: 0.70))
                    
                    if let url = selectedFileURL {
                        Text(url.lastPathComponent)
                            .font(.headline)
                            .lineLimit(1)
                        
                        Button("更换文件") {
                            selectedFileURL = nil
                        }
                        .font(.caption)
                    } else {
                        Text("选择要上传的合同文件")
                            .foregroundColor(.secondary)
                    }
                }
                .frame(maxWidth: .infinity)
                .frame(height: 200)
                .background(Color(red: 0.96, green: 0.95, blue: 0.94))
                .cornerRadius(12)
                .onTapGesture {
                    if selectedFileURL == nil {
                        showingFilePicker = true
                    }
                }
                
                // 选择按钮
                HStack(spacing: 20) {
                    Button(action: { showingFilePicker = true }) {
                        Label("文件", systemImage: "folder")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color(red: 0.91, green: 0.89, blue: 0.87))
                            .cornerRadius(8)
                    }
                    
                    PhotosPicker(selection: $selectedItem, matching: .images) {
                        Label("相册", systemImage: "photo")
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Color(red: 0.91, green: 0.89, blue: 0.87))
                            .cornerRadius(8)
                    }
                    .onChange(of: selectedItem) { item in
                        Task {
                            if let data = try? await item?.loadTransferable(type: Data.self),
                               let url = FileManager.default.temporaryDirectory.appendingPathComponent("contract_\(Date().timeIntervalSince1970).jpg") {
                                try? data.write(to: url)
                                selectedFileURL = url
                            }
                        }
                    }
                }
                
                // 进度
                if isUploading {
                    VStack(spacing: 8) {
                        ProgressView(value: uploadProgress, total: 1.0)
                            .progressViewStyle(LinearProgressViewStyle())
                        
                        Text("上传中... \(Int(uploadProgress * 100))%")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
                
                // 错误信息
                if !errorMessage.isEmpty {
                    Text(errorMessage)
                        .foregroundColor(.red)
                        .font(.caption)
                }
                
                Spacer()
                
                // 上传按钮
                Button(action: upload) {
                    Text("上传并处理")
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(selectedFileURL == nil ? Color.gray : Color(red: 0.24, green: 0.23, blue: 0.22))
                        .foregroundColor(.white)
                        .cornerRadius(8)
                }
                .disabled(selectedFileURL == nil || isUploading)
            }
            .padding()
            .navigationTitle("上传合同")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("取消") {
                        dismiss()
                    }
                }
            }
            .fileImporter(
                isPresented: $showingFilePicker,
                allowedContentTypes: [.pdf, .plainText, .image],
                allowsMultipleSelection: false
            ) { result in
                switch result {
                case .success(let urls):
                    selectedFileURL = urls.first
                case .failure(let error):
                    errorMessage = error.localizedDescription
                }
            }
        }
    }
    
    private func upload() {
        guard let fileURL = selectedFileURL else { return }
        
        isUploading = true
        errorMessage = ""
        
        Task {
            do {
                let response = try await APIClient.shared.uploadContract(fileURL: fileURL)
                await MainActor.run {
                    isUploading = false
                    onUploadComplete(response)
                    dismiss()
                }
            } catch {
                await MainActor.run {
                    isUploading = false
                    errorMessage = error.localizedDescription
                }
            }
        }
    }
}
