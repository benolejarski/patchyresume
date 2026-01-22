import { z } from 'zod';

export const ConstraintSchema = z.object({
  minLength: z.number().int().nonnegative().default(0),
  maxLength: z.number().int().positive().default(500),
  allowNumbers: z.boolean().default(false),
  allowedTools: z.array(z.string()).default([])
});

export const RetrievalSchema = z.object({
  topK: z.number().int().positive().default(5)
});

export const PatchSpecSchema = z.object({
  id: z.number().int(),
  label: z.string(),
  color: z.string(),
  promptTemplate: z.string(),
  anchorSpec: z.record(z.any()),
  constraints: ConstraintSchema,
  retrieval: RetrievalSchema
});

export const RunSpecSchema = z.object({
  resumeId: z.number().int(),
  patches: z.array(PatchSpecSchema),
  models: z.object({
    embeddingModel: z.string(),
    generationModel: z.string(),
    baseUrl: z.string().optional()
  }),
  provider: z.string().default('openai')
});

export type RunSpec = z.infer<typeof RunSpecSchema>;
export type PatchSpec = z.infer<typeof PatchSpecSchema>;
