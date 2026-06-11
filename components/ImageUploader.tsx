"use client";

import { ChangeEvent } from "react";
import { ImagePlus, X } from "lucide-react";

type ImageUploaderProps = {
  disabled?: boolean;
  file: File | null;
  onChange: (file: File | null) => void;
};

export function ImageUploader({ disabled = false, file, onChange }: ImageUploaderProps) {
  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const nextFile = event.target.files?.[0] ?? null;
    onChange(nextFile);
  }

  return (
    <div className="upload-group">
      <label className="secondary-button upload-control">
        <ImagePlus size={18} />
        <span>上传图片</span>
        <span className="upload-name">{file?.name ?? "未选择"}</span>
        <input
          accept="image/png,image/jpeg,image/jpg,image/webp"
          disabled={disabled}
          onChange={handleFileChange}
          type="file"
        />
      </label>
      {file ? (
        <button
          aria-label="移除已选择图片"
          className="icon-button"
          disabled={disabled}
          onClick={() => onChange(null)}
          type="button"
        >
          <X size={17} />
        </button>
      ) : null}
    </div>
  );
}
