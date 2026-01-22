import { describe, it, expect } from 'vitest';
import { RunSpecSchema } from '../src/schemas';

describe('RunSpecSchema', () => {
  it('parses a minimal run spec', () => {
    const spec = RunSpecSchema.parse({
      resumeId: 1,
      provider: 'openai',
      models: {
        embeddingModel: 'text-embedding-3-small',
        generationModel: 'gpt-4o-mini',
        baseUrl: 'https://api.openai.com/v1'
      },
      patches: [
        {
          id: 10,
          label: 'Summary',
          color: '#ff0000',
          promptTemplate: 'Rewrite summary.',
          anchorSpec: { paragraphIndex: 2 },
          constraints: {
            minLength: 20,
            maxLength: 200,
            allowNumbers: false,
            allowedTools: ['Python']
          },
          retrieval: { topK: 5 }
        }
      ]
    });

    expect(spec.resumeId).toBe(1);
    expect(spec.patches[0].constraints.allowedTools).toContain('Python');
  });
});
